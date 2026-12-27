"""Web address for the college admission guides."""

from fastapi import APIRouter

from vidyora.modules.admissions.schemas import AdmissionsOutput
from vidyora.modules.admissions.service import all_guides
from vidyora.modules.identity.dependencies import CurrentUser, DatabaseSession
from vidyora.modules.roadmaps.service import get_roadmap

router = APIRouter(prefix="/admissions", tags=["admissions"])


@router.get("")
def read(user: CurrentUser, session: DatabaseSession) -> AdmissionsOutput:
    roadmap = get_roadmap(session, user.id)
    return AdmissionsOutput(
        goal=roadmap.goal,
        career=roadmap.career.slug if roadmap.career else None,
        guides=all_guides(),
    )
