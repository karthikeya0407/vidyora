"""Web addresses for the Learn page."""

from typing import Annotated

from fastapi import APIRouter, Query

from vidyora.modules.identity.dependencies import CurrentUser, DatabaseSession
from vidyora.modules.library import service
from vidyora.modules.library.schemas import ResourceOutput, SaveInput, Wanted

router = APIRouter(prefix="/library", tags=["library"])


@router.get("")
def find(
    wanted: Annotated[Wanted, Query()], user: CurrentUser, session: DatabaseSession
) -> list[ResourceOutput]:
    return service.find(session, user.id, wanted)


@router.put("/{resource_id}/saved", status_code=204)
def save(resource_id: str, data: SaveInput, user: CurrentUser, session: DatabaseSession) -> None:
    service.save(session, user.id, resource_id, data.saved)
