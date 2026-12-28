"""Makes one plan for each study day and keeps what the student does with it."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import cast
from uuid import UUID, uuid7

from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from vidyora.core.errors import AppError
from vidyora.modules.planner.ideas import find_ideas
from vidyora.modules.planner.models import PlanBreak, PlanDay, PlanSettings, PlanTask
from vidyora.modules.planner.rules import (
    EXAM_IS_NEAR,
    choose,
    is_too_much,
    lighten,
    next_study_day,
    practice_share,
)
from vidyora.modules.planner.schemas import (
    DayOutput,
    ExamInput,
    ExamOutput,
    First,
    OwnTaskInput,
    PlanOutput,
    TaskOutput,
)
from vidyora.modules.profiles.service import get_profile
from vidyora.modules.roadmaps.schemas import RoadmapOutput
from vidyora.modules.roadmaps.service import get_roadmap

# Used until the student tells us their own study time.
USUAL_DAYS, USUAL_MINUTES = [1, 2, 3, 4, 5, 6], 30
LOOK_BACK = timedelta(days=60)
MOST_OWN_TASKS = 30  # waiting at the same time

NO_TASK = AppError(404, "task_not_found", "This task is no longer in your plan.")
PLAN_CHANGED = AppError(409, "plan_changed", "Your plan has changed. Open it again.")
ON_A_BREAK = AppError(409, "on_a_break", "End your break first.")
WRONG_DAY = AppError(422, "wrong_day", "Choose a day from today up to one year from now.")
WRONG_EXAM_DAY = AppError(
    422, "wrong_exam_day", "Choose an exam day from tomorrow up to three years from now."
)
ENOUGH_TASKS = AppError(
    409, "enough_tasks", "You have 30 unfinished tasks of your own. Finish or remove one first."
)


@dataclass
class About:
    """What the plan depends on."""

    roadmap: RoadmapOutput
    study_days: list[int]
    minutes: int
    time_guessed: bool
    styles: Sequence[str]
    first: First | None
    exam_name: str | None
    exam_day: date | None  # empty again once the exam is over

    @property
    def career(self) -> str | None:
        return self.roadmap.career.slug if self.roadmap.career else None


def get_plan(session: Session, user_id: UUID, today: date) -> PlanOutput:
    """Makes today's plan if there is none yet, or if the goal or the study time has changed."""
    _wait_for_turn(session, user_id)
    about = _about(session, user_id, today)
    back_on = _back_on(session, user_id, today)
    plan = session.get(PlanDay, (user_id, today))
    if not back_on:
        studying = today.isoweekday() in about.study_days and today != about.exam_day
        _bring_own_tasks(session, user_id, today, today if plan or studying else None, about)
        if plan and (plan.minutes, plan.career) != (about.minutes, about.career):
            plan = _make_again(session, user_id, today, about)
        elif plan is None and studying:
            plan = _make(session, user_id, today, about)
    session.commit()

    monday = today - timedelta(days=today.weekday())
    tasks = _tasks(session, user_id, monday - timedelta(days=7))
    week = [monday + timedelta(days=number) for number in range(7)]
    return PlanOutput(
        today=today,
        state="break"
        if back_on
        else "study"
        if plan
        else "exam"
        if today == about.exam_day
        else "rest",
        tasks=[_shown(task) for task in tasks if task.day == today],
        coming=[_shown(task) for task in tasks if task.day > today],
        lighter=bool(plan and plan.lighter),
        next_day=_next_day(about, back_on, today),
        back_on=back_on,
        minutes=about.minutes,
        time_guessed=about.time_guessed,
        has_roadmap=about.career is not None,
        first=about.first,
        exam=ExamOutput(
            name=about.exam_name, day=about.exam_day, days_left=(about.exam_day - today).days
        )
        if about.exam_name and about.exam_day
        else None,
        week=[
            DayOutput(
                day=day,
                study=day.isoweekday() in about.study_days
                and day != about.exam_day
                and not (back_on and today <= day < back_on),
                planned=sum(task.minutes for task in tasks if task.day == day),
                done=sum(task.minutes for task in tasks if task.day == day and task.done_at),
            )
            for day in week
        ],
        last_week=sum(task.minutes for task in tasks if task.day < monday and task.done_at),
    )


def start(session: Session, user_id: UUID, today: date) -> None:
    """For a student who wants to study on a rest day."""
    _wait_for_turn(session, user_id)
    if _back_on(session, user_id, today):
        raise ON_A_BREAK
    if session.get(PlanDay, (user_id, today)) is None:
        _make(session, user_id, today, _about(session, user_id, today))
    session.commit()


def mark(session: Session, user_id: UUID, task_id: UUID, done: bool) -> None:
    task = _find(session, user_id, task_id)
    if done != (task.done_at is not None):
        task.done_at = datetime.now(UTC) if done else None
    session.commit()


def move(session: Session, user_id: UUID, task_id: UUID, today: date) -> None:
    """Only to the next study day. Moved tasks take room there, so days never get fuller."""
    _wait_for_turn(session, user_id)
    task = _find(session, user_id, task_id)
    if task.day != today or task.done_at:
        raise PLAN_CHANGED
    task.day = _next_day(_about(session, user_id, today), None, today)
    task.moved = True
    session.commit()


def add_own(session: Session, user_id: UUID, data: OwnTaskInput, today: date) -> None:
    """Today's plan makes room for it, so the day does not get longer than it must."""
    _wait_for_turn(session, user_id)
    if not today <= data.day <= today + timedelta(days=366):
        raise WRONG_DAY
    back_on = _back_on(session, user_id, today)
    if back_on and data.day < back_on:
        raise ON_A_BREAK
    waiting = session.scalar(
        select(func.count())
        .select_from(PlanTask)
        .where(
            PlanTask.user_id == user_id,
            PlanTask.ref.startswith("own:"),
            PlanTask.done_at.is_(None),
        )
    )
    if waiting and waiting >= MOST_OWN_TASKS:
        raise ENOUGH_TASKS
    session.add(
        PlanTask(
            user_id=user_id,
            day=data.day,
            position=0,
            ref=f"own:{uuid7()}",
            title=data.title,
            detail="",
            link="",
            minutes=data.minutes,
        )
    )
    session.flush()
    _fit_today(session, user_id, today)
    session.commit()


def remove_own(session: Session, user_id: UUID, task_id: UUID, today: date) -> None:
    _wait_for_turn(session, user_id)
    task = _find(session, user_id, task_id)
    if not task.own:
        raise NO_TASK
    session.delete(task)
    session.flush()
    _fit_today(session, user_id, today)
    session.commit()


def choose_first(session: Session, user_id: UUID, first: First | None, today: date) -> None:
    _wait_for_turn(session, user_id)
    _save_settings(session, user_id, first=first)
    if session.get(PlanDay, (user_id, today)):
        _make_again(session, user_id, today, _about(session, user_id, today))
    session.commit()


def set_exam(session: Session, user_id: UUID, exam: ExamInput | None, today: date) -> None:
    _wait_for_turn(session, user_id)
    if exam and not today < exam.day <= today + timedelta(days=3 * 366):
        raise WRONG_EXAM_DAY
    _save_settings(
        session,
        user_id,
        exam_name=exam.name if exam else None,
        exam_day=exam.day if exam else None,
    )
    if session.get(PlanDay, (user_id, today)):
        _make_again(session, user_id, today, _about(session, user_id, today))
    session.commit()


def saved_exam(session: Session, user_id: UUID, today: date) -> ExamInput | None:
    """The exam in the plan, until it is over."""
    chosen = all_settings(session, user_id)
    if not chosen or not chosen.exam_name or not chosen.exam_day or chosen.exam_day < today:
        return None
    return ExamInput(name=chosen.exam_name, day=chosen.exam_day)


def take_break(session: Session, user_id: UUID, days: int | None, today: date) -> None:
    """Our unfinished tasks are dropped and chosen again later. The student's own ones wait."""
    _wait_for_turn(session, user_id)
    if days is None:
        session.execute(delete(PlanBreak).where(PlanBreak.user_id == user_id))
        session.commit()
        return
    back_on = today + timedelta(days=days)
    session.execute(
        insert(PlanBreak)
        .values(user_id=user_id, back_on=back_on)
        .on_conflict_do_update(index_elements=["user_id"], set_={"back_on": back_on})
    )
    session.execute(
        delete(PlanTask).where(
            PlanTask.user_id == user_id,
            PlanTask.day >= today,
            PlanTask.day < back_on,
            PlanTask.done_at.is_(None),
            PlanTask.ref.not_like("own:%"),
        )
    )
    about = _about(session, user_id, today)
    _bring_own_tasks(session, user_id, back_on, _next_day(about, back_on, today), about)
    session.execute(delete(PlanDay).where(PlanDay.user_id == user_id, PlanDay.day >= today))
    session.commit()


def all_tasks(session: Session, user_id: UUID) -> Sequence[PlanTask]:
    return _tasks(session, user_id, date.min)


def all_days(session: Session, user_id: UUID) -> Sequence[PlanDay]:
    return session.scalars(
        select(PlanDay).where(PlanDay.user_id == user_id).order_by(PlanDay.day)
    ).all()


def all_settings(session: Session, user_id: UUID) -> PlanSettings | None:
    return session.get(PlanSettings, user_id)


def _save_settings(session: Session, user_id: UUID, **values: object) -> None:
    session.execute(
        insert(PlanSettings)
        .values(user_id=user_id, **values)
        .on_conflict_do_update(index_elements=["user_id"], set_=values)
    )
    session.expire_all()


def _bring_own_tasks(
    session: Session, user_id: UUID, before: date, to: date | None, about: About
) -> None:
    """What a student wrote down, such as homework, waits until it is finished or removed."""
    session.execute(
        update(PlanTask)
        .where(
            PlanTask.user_id == user_id,
            PlanTask.day < before,
            PlanTask.done_at.is_(None),
            PlanTask.ref.startswith("own:"),
        )
        .values(day=to or _next_day(about, None, before), moved=True)
    )


def _fit_today(session: Session, user_id: UUID, today: date) -> None:
    if session.get(PlanDay, (user_id, today)):
        _make(session, user_id, today, _about(session, user_id, today))


def _make_again(session: Session, user_id: UUID, today: date, about: About) -> PlanDay:
    """Keeps what is finished, moved here or the student's own."""
    session.execute(
        delete(PlanTask).where(
            PlanTask.user_id == user_id,
            PlanTask.day == today,
            PlanTask.done_at.is_(None),
            PlanTask.moved.is_(False),
            PlanTask.ref.not_like("own:%"),
        )
    )
    return _make(session, user_id, today, about)


def _make(session: Session, user_id: UUID, today: date, about: About) -> PlanDay:
    """Fills the time that is still free today. If there is too little, our last tasks go."""
    recent = _tasks(session, user_id, today - LOOK_BACK)
    past = [task for task in recent if task.day < today]
    here = [task for task in recent if task.day == today]
    planned_days = session.scalars(
        select(PlanDay.day)
        .where(
            PlanDay.user_id == user_id,
            PlanDay.day < today,
            PlanDay.day >= today - timedelta(days=14),
        )
        .order_by(PlanDay.day.desc())
        .limit(3)
    ).all()
    of_day = [[task for task in past if task.day == day] for day in planned_days]
    lighter = is_too_much(
        [sum(task.minutes for task in tasks) for tasks in of_day],
        [sum(task.minutes for task in tasks if task.done_at) for tasks in of_day],
    )

    days_to_exam = (about.exam_day - today).days if about.exam_day else None
    lighter = lighter or days_to_exam == 1
    minutes = lighten(about.minutes) if lighter else about.minutes
    taken = {task.ref for task in recent if task.day >= today}
    ours = [task for task in here if not (task.done_at or task.moved or task.own)]
    while ours and sum(task.minutes for task in here) > minutes:
        last = ours.pop()
        here.remove(last)
        session.delete(last)

    ideas = find_ideas(
        session,
        user_id,
        today,
        about.roadmap,
        about.styles,
        past,
        about.first,
        days_to_exam is not None and days_to_exam <= EXAM_IS_NEAR,
    )
    chosen = choose(
        minutes - sum(task.minutes for task in here),
        [idea for idea in ideas.practice if idea.ref not in taken],
        [idea for idea in ideas.study if idea.ref not in taken],
        ideas.exam if not lighter and ideas.exam and ideas.exam.ref not in taken else None,
        practised_last_time=any(
            not task.ref.startswith(("resource:", "pdf:", "project:", "own:"))
            for tasks in of_day[:1]
            for task in tasks
        ),
        for_practice=practice_share(about.first, days_to_exam),
    )
    first = max((task.position for task in here), default=0) + 1
    session.add_all(
        PlanTask(
            user_id=user_id,
            day=today,
            position=first + number,
            ref=idea.ref,
            title=idea.title,
            detail=idea.detail,
            link=idea.link,
            minutes=idea.minutes,
            pdf_id=idea.pdf_id,
        )
        for number, idea in enumerate(chosen)
    )
    plan = session.merge(
        PlanDay(
            user_id=user_id,
            day=today,
            minutes=about.minutes,
            career=about.career,
            lighter=lighter,
        )
    )
    session.flush()
    return plan


def _about(session: Session, user_id: UUID, today: date) -> About:
    profile = get_profile(session, user_id)
    chosen = all_settings(session, user_id)
    exam = chosen if chosen and chosen.exam_day and chosen.exam_day >= today else None
    time = profile.time
    return About(
        roadmap=get_roadmap(session, user_id),
        study_days=list(time.study_days) or USUAL_DAYS,
        minutes=time.daily_minutes or USUAL_MINUTES,
        time_guessed=not time.study_days or time.daily_minutes is None,
        styles=profile.learning.learning_styles,
        first=cast(First | None, chosen.first) if chosen else None,
        exam_name=exam.exam_name if exam else None,
        exam_day=exam.exam_day if exam else None,
    )


def _wait_for_turn(session: Session, user_id: UUID) -> None:
    """The dashboard and the plan may open together, and must not both make a plan."""
    session.execute(select(func.pg_advisory_xact_lock(func.hashtextextended(str(user_id), 12))))


def _back_on(session: Session, user_id: UUID, today: date) -> date | None:
    found = session.scalar(select(PlanBreak.back_on).where(PlanBreak.user_id == user_id))
    return found if found and found > today else None


def _next_day(about: About, back_on: date | None, today: date) -> date:
    day = next_study_day(back_on - timedelta(days=1) if back_on else today, about.study_days)
    return next_study_day(day, about.study_days) if day == about.exam_day else day


def _tasks(session: Session, user_id: UUID, since: date) -> Sequence[PlanTask]:
    return session.scalars(
        select(PlanTask)
        .where(PlanTask.user_id == user_id, PlanTask.day >= since)
        .order_by(PlanTask.day, PlanTask.moved.desc(), PlanTask.position, PlanTask.id)
    ).all()


def _find(session: Session, user_id: UUID, task_id: UUID) -> PlanTask:
    task = session.scalar(
        select(PlanTask).where(PlanTask.id == task_id, PlanTask.user_id == user_id)
    )
    if task is None:
        raise NO_TASK
    return task


def _shown(task: PlanTask) -> TaskOutput:
    return TaskOutput(
        id=task.id,
        title=task.title,
        detail=task.detail,
        link=task.link,
        minutes=task.minutes,
        moved=task.moved,
        done=task.done_at is not None,
        own=task.own,
        day=task.day,
    )
