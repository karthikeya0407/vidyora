"""Web addresses for AI advice. They only ever act on the logged-in person."""

from fastapi import APIRouter

from vidyora.modules.advice import service
from vidyora.modules.advice.schemas import AdviceOutput, QuestionInput
from vidyora.modules.ai.gateway import ActiveAI
from vidyora.modules.identity.dependencies import CurrentUser, DatabaseSession

router = APIRouter(prefix="/advice", tags=["advice"])


@router.get("")
def read(user: CurrentUser, session: DatabaseSession, ai: ActiveAI) -> AdviceOutput:
    return service.get_advice(session, user.id, ai)


@router.post("/turn-on", status_code=204)
def turn_on(user: CurrentUser, session: DatabaseSession) -> None:
    service.turn_on(session, user.id)


@router.post("/turn-off", status_code=204)
def turn_off(user: CurrentUser, session: DatabaseSession) -> None:
    service.turn_off(session, user.id)


@router.post("/questions", status_code=204)
def ask(data: QuestionInput, user: CurrentUser, session: DatabaseSession, ai: ActiveAI) -> None:
    service.ask(session, user.id, ai, data.question)
