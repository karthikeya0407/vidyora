"""Web addresses for the list of every job."""

from typing import Annotated

from fastapi import APIRouter, Query

from vidyora.modules.identity.dependencies import CurrentUser, DatabaseSession
from vidyora.modules.jobs import service
from vidyora.modules.jobs.schemas import JobOutput, JobResults, JobSearch
from vidyora.modules.profiles.schemas import ProfileOutput
from vidyora.modules.profiles.service import choose_goal

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("")
def search(
    _user: CurrentUser, session: DatabaseSession, wanted: Annotated[JobSearch, Query()]
) -> JobResults:
    return service.search(session, wanted)


@router.get("/{slug}")
def read(slug: str, _user: CurrentUser, session: DatabaseSession) -> JobOutput:
    return JobOutput.model_validate(service.get(session, slug))


@router.post("/{slug}/goal")
def make_goal(slug: str, user: CurrentUser, session: DatabaseSession) -> ProfileOutput:
    return choose_goal(session, user.id, service.get(session, slug).title)
