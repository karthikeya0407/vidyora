"""Web addresses for the chat. They only ever act on the logged-in person."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import StreamingResponse
from pydantic import ValidationError

from vidyora.core.request_size import one_more_file
from vidyora.modules.ai.gateway import ActiveAI
from vidyora.modules.ai.stream import answer_in_pieces, one_more_answer, stop
from vidyora.modules.chat import service
from vidyora.modules.chat.schemas import (
    AgainInput,
    ChatHome,
    ChatOutput,
    MessageInput,
    RatingInput,
    SettingsInput,
    StopInput,
)
from vidyora.modules.identity.dependencies import CurrentUser, DatabaseSession

router = APIRouter(prefix="/chats", tags=["chat"])


async def read_message(request: Request, user: CurrentUser) -> MessageInput:
    """Photos make this large, so nothing is read before we know who sends it."""
    async with one_more_file(user.id):
        body = await request.body()
    try:
        return MessageInput.model_validate_json(body)
    except ValidationError as error:
        # The same shape as FastAPI's own, which always begins with where the problem was.
        problems = [one | {"loc": ("body", *one["loc"])} for one in error.errors()]
        raise RequestValidationError(problems) from None


@router.get("")
def read_home(user: CurrentUser, session: DatabaseSession, ai: ActiveAI) -> ChatHome:
    return service.get_home(session, user.id, ai)


@router.post("/turn-on", status_code=204)
def turn_on(user: CurrentUser, session: DatabaseSession) -> None:
    service.turn_on(session, user.id)


@router.post("/turn-off", status_code=204)
def turn_off(user: CurrentUser, session: DatabaseSession) -> None:
    service.turn_off(session, user.id)


@router.post("/allow-pdf-pages", status_code=204)
def allow_pdf_pages(user: CurrentUser, session: DatabaseSession) -> None:
    service.allow_pdf_pages(session, user.id)


@router.post("/allow-photos", status_code=204)
def allow_photos(user: CurrentUser, session: DatabaseSession) -> None:
    service.allow_photos(session, user.id)


@router.put("/settings", status_code=204)
def change_settings(data: SettingsInput, user: CurrentUser, session: DatabaseSession) -> None:
    service.change_settings(session, user.id, data)


@router.post("/messages")
def send_message(
    data: Annotated[MessageInput, Depends(read_message)],
    user: CurrentUser,
    session: DatabaseSession,
    ai: ActiveAI,
) -> StreamingResponse:
    with one_more_answer(user.id):
        job = service.prepare(session, user.id, ai, data)
    return answer_in_pieces(
        session.get_bind(),
        job.user_id,
        lambda own, listener: service.write_answer(own, ai, job, listener),
    )


@router.post("/stop", status_code=204)
def stop_answer(data: StopInput, user: CurrentUser) -> None:
    stop(user.id, data.answer_id)


@router.put("/turns/{turn_id}/rating", status_code=204)
def rate(turn_id: UUID, data: RatingInput, user: CurrentUser, session: DatabaseSession) -> None:
    service.rate(session, user.id, turn_id, data.helpful)


@router.get("/turns/{turn_id}/photos/{number}")
def read_photo(turn_id: UUID, number: int, user: CurrentUser, session: DatabaseSession) -> Response:
    return Response(
        service.get_photo(session, user.id, turn_id, number),
        media_type="image/jpeg",
        headers={"Content-Security-Policy": "sandbox", "X-Content-Type-Options": "nosniff"},
    )


@router.post("/{chat_id}/again")
def answer_again(
    chat_id: UUID, data: AgainInput, user: CurrentUser, session: DatabaseSession, ai: ActiveAI
) -> StreamingResponse:
    with one_more_answer(user.id):
        job = service.prepare_again(session, user.id, ai, chat_id, data)
    return answer_in_pieces(
        session.get_bind(),
        job.user_id,
        lambda own, listener: service.write_answer(own, ai, job, listener),
    )


@router.get("/{chat_id}")
def read_chat(chat_id: UUID, user: CurrentUser, session: DatabaseSession) -> ChatOutput:
    return service.get_chat(session, user.id, chat_id)


@router.post("/{chat_id}/delete", status_code=204)
def delete_chat(chat_id: UUID, user: CurrentUser, session: DatabaseSession) -> None:
    service.delete_chat(session, user.id, chat_id)
