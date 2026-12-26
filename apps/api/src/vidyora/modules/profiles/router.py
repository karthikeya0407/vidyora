"""Web addresses for the student profile. They only ever act on the logged-in person."""

from fastapi import APIRouter

from vidyora.modules.identity.dependencies import CurrentUser, DatabaseSession
from vidyora.modules.profiles import service
from vidyora.modules.profiles.schemas import (
    GoalAnswers,
    LearningAnswers,
    PlaceAnswers,
    ProfileOutput,
    SkillsAnswers,
    SkipInput,
    StudiesAnswers,
    TimeAnswers,
)

router = APIRouter(prefix="/profile", tags=["profile"])


@router.get("")
def read(user: CurrentUser, session: DatabaseSession) -> ProfileOutput:
    return service.get_profile(session, user.id)


@router.put("/place")
def place(data: PlaceAnswers, user: CurrentUser, session: DatabaseSession) -> ProfileOutput:
    return service.save_place(session, user.id, data)


@router.put("/studies")
def studies(data: StudiesAnswers, user: CurrentUser, session: DatabaseSession) -> ProfileOutput:
    return service.save_studies(session, user.id, data)


@router.put("/goal")
def goal(data: GoalAnswers, user: CurrentUser, session: DatabaseSession) -> ProfileOutput:
    return service.save_goal(session, user.id, data)


@router.put("/skills")
def skills(data: SkillsAnswers, user: CurrentUser, session: DatabaseSession) -> ProfileOutput:
    return service.save_skills(session, user.id, data)


@router.put("/learning")
def learning(data: LearningAnswers, user: CurrentUser, session: DatabaseSession) -> ProfileOutput:
    return service.save_learning(session, user.id, data)


@router.put("/time")
def time(data: TimeAnswers, user: CurrentUser, session: DatabaseSession) -> ProfileOutput:
    return service.save_time(session, user.id, data)


@router.post("/skip")
def skip(data: SkipInput, user: CurrentUser, session: DatabaseSession) -> ProfileOutput:
    return service.skip(session, user.id, data.step)
