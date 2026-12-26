"""Puts a student's goal, the official steps and their progress together."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from vidyora.core.errors import AppError
from vidyora.modules.careers import service as careers
from vidyora.modules.careers.models import Career, CareerFact
from vidyora.modules.careers.schemas import CareerSummary, FactOutput
from vidyora.modules.profiles.models import CareerGoal, StudentProfile
from vidyora.modules.roadmaps.models import StepProgress
from vidyora.modules.roadmaps.schemas import RoadmapOutput, StepOutput, StepStatus


def _steps_for(career: Career, home: str | None) -> list[CareerFact]:
    """The student's own country if we have it, otherwise the first country we do have."""
    countries = [fact.country_code for fact in career.facts]
    if not countries:
        return []
    country = home if home in countries else countries[0]
    return [fact for fact in career.facts if fact.country_code == country]


def get_roadmap(session: Session, user_id: UUID) -> RoadmapOutput:
    goal = session.scalar(
        select(CareerGoal.title).where(CareerGoal.user_id == user_id, CareerGoal.is_primary)
    )
    career = careers.find_by_name(session, goal) if goal else None
    if career is None:
        return RoadmapOutput(goal=goal)
    home = session.scalar(
        select(StudentProfile.country_code).where(StudentProfile.user_id == user_id)
    )
    progress = {
        row.step_key: row
        for row in session.scalars(
            select(StepProgress).where(
                StepProgress.user_id == user_id, StepProgress.career_slug == career.slug
            )
        )
    }
    steps = [
        StepOutput.model_validate(
            FactOutput.model_validate(fact).model_dump()
            | {
                "progress": progress[fact.key].status if fact.key in progress else None,
                "changed_at": progress[fact.key].changed_at if fact.key in progress else None,
            }
        )
        for fact in _steps_for(career, home)
    ]
    return RoadmapOutput(
        goal=goal,
        career=CareerSummary.model_validate(career),
        steps=steps,
        next_key=next((step.key for step in steps if step.progress is None), None),
        not_confirmed=career.not_confirmed,
    )


def mark_step(
    session: Session, user_id: UUID, slug: str, key: str, status: StepStatus | None
) -> None:
    if key not in [fact.key for fact in careers.get(session, slug).facts]:
        raise AppError(404, "step_not_found", "This step is no longer part of the roadmap.")
    row = {"user_id": user_id, "career_slug": slug, "step_key": key}
    if status is None:
        session.execute(delete(StepProgress).filter_by(**row))
    else:
        session.execute(
            insert(StepProgress)
            .values(**row, status=status)
            .on_conflict_do_update(
                index_elements=list(row), set_={"status": status, "changed_at": func.now()}
            )
        )
    session.commit()


def all_progress(session: Session, user_id: UUID) -> Sequence[StepProgress]:
    """Every career, including ones that are no longer the goal."""
    return session.scalars(
        select(StepProgress)
        .where(StepProgress.user_id == user_id)
        .order_by(StepProgress.changed_at, StepProgress.step_key)
    ).all()
