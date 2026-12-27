"""Web address for the Skill Passport. It only ever shows the logged-in person's own."""

from fastapi import APIRouter

from vidyora.modules.identity.dependencies import CurrentUser, DatabaseSession
from vidyora.modules.skills.schemas import PassportOutput
from vidyora.modules.skills.service import get_passport

router = APIRouter(prefix="/skills", tags=["skills"])


@router.get("")
def read(user: CurrentUser, session: DatabaseSession) -> PassportOutput:
    passport = get_passport(session, user.id)
    session.commit()  # keeps the tests whose time ran out as finished
    return passport
