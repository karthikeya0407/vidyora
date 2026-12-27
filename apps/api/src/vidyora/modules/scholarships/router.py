"""Web address for the Scholarships page.

It always sends the whole list. Students choose what fits them in their own browser, so VIDYORA
does not receive their community, disability or family situation. A scholarship they save can hint
at it, so the page tells them before they save one.
"""

from fastapi import APIRouter

from vidyora.modules.identity.dependencies import CurrentUser, DatabaseSession
from vidyora.modules.planner.router import Today
from vidyora.modules.scholarships.schemas import SaveInput, ScholarshipsOutput
from vidyora.modules.scholarships.service import all_saved, listed, save

router = APIRouter(prefix="/scholarships", tags=["scholarships"])


@router.get("")
def read(user: CurrentUser, session: DatabaseSession, today: Today) -> ScholarshipsOutput:
    saved = frozenset(row.scholarship_id for row in all_saved(session, user.id))
    return ScholarshipsOutput(today=today, scholarships=listed(today, saved))


@router.put("/{scholarship_id}/saved", status_code=204)
def change(
    scholarship_id: str, data: SaveInput, user: CurrentUser, session: DatabaseSession
) -> None:
    save(session, user.id, scholarship_id, data.saved)
