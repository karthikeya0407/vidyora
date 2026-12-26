"""Web addresses for the chat. They only ever act on the logged-in person."""

import asyncio
import json
from collections.abc import AsyncIterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress
from typing import Any
from uuid import UUID

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from sqlalchemy import Connection, Engine

from vidyora.modules.ai.gateway import AI, ActiveAI
from vidyora.modules.chat import service
from vidyora.modules.chat.schemas import ChatHome, ChatOutput, MessageInput
from vidyora.modules.identity.dependencies import CurrentUser, DatabaseSession

router = APIRouter(prefix="/chats", tags=["chat"])

# Answers are written here, apart from the web requests, so they never slow down other pages.
writers = ThreadPoolExecutor(32, thread_name_prefix="answer")
STILL_HERE = 10  # seconds of silence before we send an empty line to keep the connection open


@router.get("")
def read_home(user: CurrentUser, session: DatabaseSession, ai: ActiveAI) -> ChatHome:
    return service.get_home(session, user.id, ai)


@router.post("/turn-on", status_code=204)
def turn_on(user: CurrentUser, session: DatabaseSession) -> None:
    service.turn_on(session, user.id)


@router.post("/turn-off", status_code=204)
def turn_off(user: CurrentUser, session: DatabaseSession) -> None:
    service.turn_off(session, user.id)


@router.post("/messages")
def send_message(
    data: MessageInput, user: CurrentUser, session: DatabaseSession, ai: ActiveAI
) -> StreamingResponse:
    """The answer arrives as lines of JSON: many "text" lines, then one "done" or "error"."""
    job = service.prepare(session, user.id, ai, data.chat_id, data.text)
    return StreamingResponse(
        _lines(session.get_bind(), ai, job),
        media_type="application/x-ndjson",
        # "no-transform" stops anything in between from saving up the words.
        headers={"Cache-Control": "no-store, no-transform", "X-Accel-Buffering": "no"},
    )


async def _lines(bind: Engine | Connection, ai: AI, job: service.Prepared) -> AsyncIterator[str]:
    loop = asyncio.get_running_loop()
    events: asyncio.Queue[dict[str, Any]] = asyncio.Queue()

    def send(event: dict[str, Any]) -> None:
        with suppress(RuntimeError):  # the server is closing, so nobody is listening
            loop.call_soon_threadsafe(events.put_nowait, event)

    writers.submit(service.write_answer, bind, ai, job, send)
    while True:
        try:
            event = await asyncio.wait_for(events.get(), STILL_HERE)
        except TimeoutError:
            yield "\n"
            continue
        yield json.dumps(event) + "\n"
        if event["type"] != "text":
            return


@router.get("/{chat_id}")
def read_chat(chat_id: UUID, user: CurrentUser, session: DatabaseSession) -> ChatOutput:
    return service.get_chat(session, user.id, chat_id)


@router.post("/{chat_id}/delete", status_code=204)
def delete_chat(chat_id: UUID, user: CurrentUser, session: DatabaseSession) -> None:
    service.delete_chat(session, user.id, chat_id)
