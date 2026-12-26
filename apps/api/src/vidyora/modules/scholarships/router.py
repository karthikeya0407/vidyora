"""Web address for the Scholarships page.

It always sends the whole list. Students choose what fits them in their own browser, so VIDYORA
never learns their community, disability or family situation.
"""

from fastapi import APIRouter

from vidyora.modules.identity.dependencies import CurrentUser
from vidyora.modules.planner.router import Today
from vidyora.modules.scholarships.schemas import ScholarshipsOutput
from vidyora.modules.scholarships.service import listed

router = APIRouter(prefix="/scholarships", tags=["scholarships"])


@router.get("")
def read(user: CurrentUser, today: Today) -> ScholarshipsOutput:
    return ScholarshipsOutput(today=today, scholarships=listed(today))
