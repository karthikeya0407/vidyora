"""Web addresses for assignments. They only ever act on the logged-in person."""

from uuid import UUID

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from vidyora.modules.ai.gateway import ActiveAI
from vidyora.modules.ai.stream import answer_in_pieces, one_more_answer
from vidyora.modules.assignments import service
from vidyora.modules.assignments.schemas import (
    AssignmentsHome,
    DraftInput,
    HandedInOutput,
    TaskPage,
    WritingOutput,
)
from vidyora.modules.identity.dependencies import CurrentUser, DatabaseSession

router = APIRouter(prefix="/assignments", tags=["assignments"])


@router.get("")
def read_home(user: CurrentUser, session: DatabaseSession) -> AssignmentsHome:
    return service.get_home(session, user.id)


@router.get("/tasks/{task_id}")
def read_task(task_id: str, user: CurrentUser, session: DatabaseSession) -> TaskPage:
    return service.get_task(session, user.id, task_id)


@router.put("/tasks/{task_id}/draft", status_code=204)
def save_draft(task_id: str, data: DraftInput, user: CurrentUser, session: DatabaseSession) -> None:
    service.save_draft(session, user.id, task_id, data)


@router.post("/tasks/{task_id}/hand-in", status_code=201)
def hand_in(
    task_id: str, data: DraftInput, user: CurrentUser, session: DatabaseSession
) -> HandedInOutput:
    return HandedInOutput(id=service.hand_in(session, user.id, task_id, data))


@router.get("/writings/{writing_id}")
def read_writing(
    writing_id: UUID, user: CurrentUser, session: DatabaseSession, ai: ActiveAI
) -> WritingOutput:
    return service.get_writing(session, user.id, writing_id, ai)


@router.post("/writings/{writing_id}/feedback")
def give_feedback(
    writing_id: UUID, user: CurrentUser, session: DatabaseSession, ai: ActiveAI
) -> StreamingResponse:
    user_id = user.id
    with one_more_answer(user_id):
        job = service.prepare_feedback(session, user_id, writing_id, ai)
    return answer_in_pieces(
        session.get_bind(),
        user_id,
        lambda own, listener: service.write_feedback(own, user_id, ai, job, listener),
    )


@router.post("/writings/{writing_id}/delete", status_code=204)
def delete_writing(writing_id: UUID, user: CurrentUser, session: DatabaseSession) -> None:
    service.delete_writing(session, user.id, writing_id)
