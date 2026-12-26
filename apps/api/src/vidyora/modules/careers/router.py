"""Web addresses for exploring careers."""

from typing import Annotated

from fastapi import APIRouter, Query

from vidyora.modules.careers import service
from vidyora.modules.careers.schemas import CareerOutput, CareerSummary
from vidyora.modules.identity.dependencies import CurrentUser, DatabaseSession
from vidyora.modules.profiles.schemas import ProfileOutput
from vidyora.modules.profiles.service import choose_goal

router = APIRouter(prefix="/careers", tags=["careers"])


@router.get("")
def search(
    _user: CurrentUser,
    session: DatabaseSession,
    q: Annotated[str, Query(max_length=100, pattern=r"^[^\x00]*$")] = "",
) -> list[CareerSummary]:
    return [CareerSummary.model_validate(career) for career in service.search(session, q)]


@router.get("/{slug}")
def read(slug: str, _user: CurrentUser, session: DatabaseSession) -> CareerOutput:
    return CareerOutput.model_validate(service.get(session, slug))


@router.post("/{slug}/goal")
def make_goal(slug: str, user: CurrentUser, session: DatabaseSession) -> ProfileOutput:
    return choose_goal(session, user.id, service.get(session, slug).title)
