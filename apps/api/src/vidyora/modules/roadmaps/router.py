"""Web addresses for the roadmap. They only ever act on the logged-in person."""

from fastapi import APIRouter

from vidyora.modules.identity.dependencies import CurrentUser, DatabaseSession
from vidyora.modules.roadmaps import service
from vidyora.modules.roadmaps.schemas import RoadmapOutput, StepInput

router = APIRouter(prefix="/roadmap", tags=["roadmap"])


@router.get("")
def read(user: CurrentUser, session: DatabaseSession) -> RoadmapOutput:
    return service.get_roadmap(session, user.id)


@router.put("/{slug}/steps/{key}")
def mark_step(
    slug: str, key: str, data: StepInput, user: CurrentUser, session: DatabaseSession
) -> RoadmapOutput:
    service.mark_step(session, user.id, slug, key, data.status)
    return service.get_roadmap(session, user.id)
