"""Web addresses for practice tests. They only ever act on the logged-in person."""

from uuid import UUID

from fastapi import APIRouter

from vidyora.modules.identity.dependencies import CurrentUser, DatabaseSession
from vidyora.modules.practice import service
from vidyora.modules.practice.schemas import (
    AnswerInput,
    NextInput,
    PracticeHome,
    StartedOutput,
    StartInput,
    TestOutput,
)

router = APIRouter(prefix="/practice", tags=["practice"])


@router.get("")
def read_home(user: CurrentUser, session: DatabaseSession) -> PracticeHome:
    home = service.get_home(session, user.id)
    session.commit()  # keeps the tests whose time ran out as finished
    return home


@router.post("/tests", status_code=201)
def start(data: StartInput, user: CurrentUser, session: DatabaseSession) -> StartedOutput:
    return StartedOutput(id=service.start(session, user.id, data))


@router.get("/tests/{test_id}")
def read(test_id: UUID, user: CurrentUser, session: DatabaseSession) -> TestOutput:
    test = service.read(session, user.id, test_id)
    session.commit()
    return test


@router.put("/tests/{test_id}/answer", status_code=204)
def answer(test_id: UUID, data: AnswerInput, user: CurrentUser, session: DatabaseSession) -> None:
    service.answer(session, user.id, test_id, data)


@router.post("/tests/{test_id}/next", status_code=204)
def next_part(test_id: UUID, data: NextInput, user: CurrentUser, session: DatabaseSession) -> None:
    service.next_part(session, user.id, test_id, data.part)


@router.post("/tests/{test_id}/finish", status_code=204)
def finish(test_id: UUID, user: CurrentUser, session: DatabaseSession) -> None:
    service.finish(session, user.id, test_id)
