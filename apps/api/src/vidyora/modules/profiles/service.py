"""Saves onboarding answers and puts the profile together."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from vidyora.core.errors import AppError
from vidyora.modules.profiles.models import CareerGoal, ProfileItem, StudentProfile
from vidyora.modules.profiles.schemas import (
    LIST_LIMIT,
    STEPS,
    GoalAnswers,
    LearningAnswers,
    PlaceAnswers,
    ProfileOutput,
    Skill,
    SkillsAnswers,
    Step,
    StudiesAnswers,
    TimeAnswers,
)


def _open_profile(session: Session, user_id: UUID) -> StudentProfile:
    """Finds or creates the profile, and makes simultaneous saves wait their turn."""
    session.execute(insert(StudentProfile).values(user_id=user_id).on_conflict_do_nothing())
    return session.scalars(
        select(StudentProfile).where(StudentProfile.user_id == user_id).with_for_update()
    ).one()


def _move_past(profile: StudentProfile, step: Step) -> None:
    """Remembers where to continue. Going back to change an answer never moves it backwards."""
    order: tuple[str, ...] = STEPS
    if profile.next_step is None or order.index(step) < order.index(profile.next_step):
        return
    following = STEPS.index(step) + 1
    profile.next_step = STEPS[following] if following < len(STEPS) else None


def _replace_items(
    session: Session, user_id: UUID, kind: str, items: Sequence[tuple[str, str | None]]
) -> None:
    session.execute(
        delete(ProfileItem).where(ProfileItem.user_id == user_id, ProfileItem.kind == kind)
    )
    session.add_all(
        ProfileItem(user_id=user_id, kind=kind, label=label, level=level, position=position)
        for position, (label, level) in enumerate(items)
    )


def _replace_labels(session: Session, user_id: UUID, kind: str, labels: Sequence[str]) -> None:
    _replace_items(session, user_id, kind, [(label, None) for label in labels])


def _replace_goals(session: Session, user_id: UUID, main: str | None, others: list[str]) -> None:
    """Keeps the same goal record when a goal stays or moves, so later roadmaps stay attached."""
    current = {
        goal.title.lower(): goal
        for goal in session.scalars(select(CareerGoal).where(CareerGoal.user_id == user_id))
    }
    wanted = {title.lower(): title for title in ([main] if main else []) + others}
    for key, goal in current.items():
        if key in wanted:
            goal.is_primary = False
            goal.title = wanted[key]
        else:
            session.delete(goal)
    session.flush()  # free the "one main goal" place before giving it to another goal
    for key, title in wanted.items():
        is_primary = main is not None and key == main.lower()
        if key in current:
            current[key].is_primary = is_primary
        else:
            session.add(CareerGoal(user_id=user_id, title=title, is_primary=is_primary))


def save_place(session: Session, user_id: UUID, answers: PlaceAnswers) -> ProfileOutput:
    profile = _open_profile(session, user_id)
    profile.country_code = answers.country_code
    profile.region = answers.region
    profile.city = answers.city
    return _finish(session, profile, "place")


def save_studies(session: Session, user_id: UUID, answers: StudiesAnswers) -> ProfileOutput:
    profile = _open_profile(session, user_id)
    profile.education_level = answers.education_level
    profile.education_detail = answers.education_detail
    profile.stream = answers.stream
    _replace_labels(session, user_id, "subject", answers.subjects)
    return _finish(session, profile, "studies")


def save_goal(session: Session, user_id: UUID, answers: GoalAnswers) -> ProfileOutput:
    profile = _open_profile(session, user_id)
    profile.goal_undecided = answers.goal_undecided
    profile.goal_reason = answers.goal_reason
    profile.goal_knowledge = answers.goal_knowledge
    _replace_goals(session, user_id, answers.goal, answers.other_goals)
    _replace_labels(session, user_id, "interest", answers.interests)
    return _finish(session, profile, "goal")


def choose_goal(session: Session, user_id: UUID, title: str) -> ProfileOutput:
    """Makes a career the main goal. The old main goal stays, as one being considered."""
    profile = _open_profile(session, user_id)
    goals = session.scalars(
        select(CareerGoal).where(CareerGoal.user_id == user_id).order_by(CareerGoal.id)
    ).all()
    if not any(goal.is_primary and goal.title.lower() == title.lower() for goal in goals):
        others = [goal.title for goal in goals if goal.title.lower() != title.lower()]
        if len(others) > LIST_LIMIT:
            raise AppError(
                409, "too_many_goals", "Remove a career you're considering from your profile first."
            )
        profile.goal_undecided = False
        profile.goal_reason = profile.goal_knowledge = None  # these were about the old goal
        _replace_goals(session, user_id, title, others)
    session.commit()
    return get_profile(session, user_id)


def save_skills(session: Session, user_id: UUID, answers: SkillsAnswers) -> ProfileOutput:
    profile = _open_profile(session, user_id)
    skills = [(skill.label, skill.level) for skill in answers.skills]
    _replace_items(session, user_id, "skill", skills)
    _replace_labels(session, user_id, "strength", answers.strengths)
    _replace_labels(session, user_id, "difficulty", answers.difficulties)
    return _finish(session, profile, "skills")


def save_learning(session: Session, user_id: UUID, answers: LearningAnswers) -> ProfileOutput:
    profile = _open_profile(session, user_id)
    profile.language = answers.language
    profile.budget = answers.budget
    _replace_labels(session, user_id, "learning_style", answers.learning_styles)
    return _finish(session, profile, "learning")


def save_time(session: Session, user_id: UUID, answers: TimeAnswers) -> ProfileOutput:
    profile = _open_profile(session, user_id)
    profile.study_days = answers.study_days
    profile.daily_minutes = answers.daily_minutes
    profile.study_time = answers.study_time
    return _finish(session, profile, "time")


def skip(session: Session, user_id: UUID, step: Step) -> ProfileOutput:
    """Moves on without changing any answer."""
    return _finish(session, _open_profile(session, user_id), step)


def _finish(session: Session, profile: StudentProfile, step: Step) -> ProfileOutput:
    _move_past(profile, step)
    session.commit()
    return get_profile(session, profile.user_id)


def get_profile(session: Session, user_id: UUID) -> ProfileOutput:
    profile = session.get(StudentProfile, user_id)
    if profile is None:
        # Nothing answered yet. Looking at a page should not create a record.
        profile = StudentProfile(
            user_id=user_id, next_step=STEPS[0], goal_undecided=False, study_days=[]
        )
    goals = session.scalars(
        select(CareerGoal).where(CareerGoal.user_id == user_id).order_by(CareerGoal.id)
    ).all()
    items = session.scalars(
        select(ProfileItem).where(ProfileItem.user_id == user_id).order_by(ProfileItem.position)
    ).all()

    def labels(kind: str) -> list[str]:
        return [item.label for item in items if item.kind == kind]

    return ProfileOutput.model_validate(
        {
            "next_step": profile.next_step,
            "place": {
                "country_code": profile.country_code,
                "region": profile.region,
                "city": profile.city,
            },
            "studies": {
                "education_level": profile.education_level,
                "education_detail": profile.education_detail,
                "stream": profile.stream,
                "subjects": labels("subject"),
            },
            "goal": {
                "goal": next((goal.title for goal in goals if goal.is_primary), None),
                "goal_undecided": profile.goal_undecided,
                "goal_reason": profile.goal_reason,
                "goal_knowledge": profile.goal_knowledge,
                "other_goals": [goal.title for goal in goals if not goal.is_primary],
                "interests": labels("interest"),
            },
            "skills": {
                "skills": [
                    Skill.model_validate({"label": item.label, "level": item.level})
                    for item in items
                    if item.kind == "skill"
                ],
                "strengths": labels("strength"),
                "difficulties": labels("difficulty"),
            },
            "learning": {
                "language": profile.language,
                "learning_styles": labels("learning_style"),
                "budget": profile.budget,
            },
            "time": {
                "study_days": profile.study_days,
                "daily_minutes": profile.daily_minutes,
                "study_time": profile.study_time,
            },
        }
    )
