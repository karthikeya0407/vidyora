"""Makes one plan for each study day and keeps what the student does with it."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from vidyora.core.errors import AppError
from vidyora.modules.planner.ideas import find_ideas
from vidyora.modules.planner.models import PlanBreak, PlanDay, PlanTask
from vidyora.modules.planner.rules import choose, is_too_much, lighten, next_study_day
from vidyora.modules.planner.schemas import DayOutput, PlanOutput, TaskOutput
from vidyora.modules.profiles.service import get_profile
from vidyora.modules.roadmaps.schemas import RoadmapOutput
from vidyora.modules.roadmaps.service import get_roadmap

# Used until the student tells us their own study time.
USUAL_DAYS, USUAL_MINUTES = [1, 2, 3, 4, 5, 6], 30
LOOK_BACK = timedelta(days=60)

NO_TASK = AppError(404, "task_not_found", "This task is no longer in your plan.")
PLAN_CHANGED = AppError(409, "plan_changed", "Your plan has changed. Open it again.")
ON_A_BREAK = AppError(409, "on_a_break", "End your break first.")


@dataclass
class About:
    """What the plan depends on."""

    roadmap: RoadmapOutput
    study_days: list[int]
    minutes: int
    time_guessed: bool
    styles: Sequence[str]

    @property
    def career(self) -> str | None:
        return self.roadmap.career.slug if self.roadmap.career else None


def get_plan(session: Session, user_id: UUID, today: date) -> PlanOutput:
    """Makes today's plan if there is none yet, or if the goal or the study time has changed."""
    _wait_for_turn(session, user_id)
    about = _about(session, user_id)
    back_on = _back_on(session, user_id, today)
    plan = session.get(PlanDay, (user_id, today))
    if not back_on:
        if plan and (plan.minutes, plan.career) != (about.minutes, about.career):
            session.execute(
                delete(PlanTask).where(
                    PlanTask.user_id == user_id,
                    PlanTask.day == today,
                    PlanTask.done_at.is_(None),
                    PlanTask.moved.is_(False),
                )
            )
            plan = _make(session, user_id, today, about)
        elif plan is None and today.isoweekday() in about.study_days:
            plan = _make(session, user_id, today, about)
    session.commit()

    monday = today - timedelta(days=today.weekday())
    tasks = _tasks(session, user_id, monday - timedelta(days=7))
    week = [monday + timedelta(days=number) for number in range(7)]
    return PlanOutput(
        today=today,
        state="break" if back_on else "study" if plan else "rest",
        tasks=[_shown(task) for task in tasks if task.day == today and not back_on],
        lighter=bool(plan and plan.lighter),
        next_day=_next_day(about, back_on, today),
        back_on=back_on,
        minutes=about.minutes,
        time_guessed=about.time_guessed,
        has_roadmap=about.career is not None,
        week=[
            DayOutput(
                day=day,
                study=day.isoweekday() in about.study_days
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
        _make(session, user_id, today, _about(session, user_id))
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
    task.day = next_study_day(today, _about(session, user_id).study_days)
    task.moved = True
    session.commit()


def take_break(session: Session, user_id: UUID, days: int | None, today: date) -> None:
    """Unfinished tasks are dropped, because they are chosen again after the break."""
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
        )
    )
    session.execute(delete(PlanDay).where(PlanDay.user_id == user_id, PlanDay.day >= today))
    session.commit()


def all_tasks(session: Session, user_id: UUID) -> Sequence[PlanTask]:
    return _tasks(session, user_id, date.min)


def all_days(session: Session, user_id: UUID) -> Sequence[PlanDay]:
    return session.scalars(
        select(PlanDay).where(PlanDay.user_id == user_id).order_by(PlanDay.day)
    ).all()


def _make(session: Session, user_id: UUID, today: date, about: About) -> PlanDay:
    """Fills the time that today's finished and moved tasks leave free."""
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

    ideas = find_ideas(session, user_id, today, about.roadmap, about.styles, past)
    taken = {task.ref for task in recent if task.day >= today}
    chosen = choose(
        (lighten(about.minutes) if lighter else about.minutes) - sum(task.minutes for task in here),
        [idea for idea in ideas.practice if idea.ref not in taken],
        [idea for idea in ideas.study if idea.ref not in taken],
        ideas.exam if not lighter and ideas.exam and ideas.exam.ref not in taken else None,
        practised_last_time=any(
            not task.ref.startswith(("resource:", "pdf:")) for tasks in of_day[:1] for task in tasks
        ),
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


def _about(session: Session, user_id: UUID) -> About:
    profile = get_profile(session, user_id)
    time = profile.time
    return About(
        roadmap=get_roadmap(session, user_id),
        study_days=list(time.study_days) or USUAL_DAYS,
        minutes=time.daily_minutes or USUAL_MINUTES,
        time_guessed=not time.study_days or time.daily_minutes is None,
        styles=profile.learning.learning_styles,
    )


def _wait_for_turn(session: Session, user_id: UUID) -> None:
    """The dashboard and the plan may open together, and must not both make a plan."""
    session.execute(select(func.pg_advisory_xact_lock(func.hashtextextended(str(user_id), 12))))


def _back_on(session: Session, user_id: UUID, today: date) -> date | None:
    found = session.scalar(select(PlanBreak.back_on).where(PlanBreak.user_id == user_id))
    return found if found and found > today else None


def _next_day(about: About, back_on: date | None, today: date) -> date:
    return next_study_day(back_on - timedelta(days=1) if back_on else today, about.study_days)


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
    )
