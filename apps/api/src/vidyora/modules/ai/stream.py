"""Sends an answer to the browser while the AI is still writing it."""

import asyncio
import json
import logging
from collections.abc import AsyncIterator, Callable
from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress
from typing import Any
from uuid import UUID

from fastapi.responses import StreamingResponse
from sqlalchemy import Connection, Engine
from sqlalchemy.orm import Session

from vidyora.core.database import act_as
from vidyora.core.errors import AppError
from vidyora.modules.ai import gateway

log = logging.getLogger("vidyora.ai")

Send = Callable[[dict[str, Any]], None]
# Writes one answer with its own database session, and returns what "done" should tell.
Work = Callable[[Session, Send], dict[str, Any]]

# Answers are written here, apart from the web requests, so they never slow down other pages.
writers = ThreadPoolExecutor(32, thread_name_prefix="answer")
STILL_HERE = 10  # seconds of silence before we send an empty line to keep the connection open


def answer_in_pieces(bind: Engine | Connection, user_id: UUID, work: Work) -> StreamingResponse:
    """The answer arrives as lines of JSON: many "text" lines, then one "done" or "error"."""
    return StreamingResponse(
        _lines(bind, user_id, work),
        media_type="application/x-ndjson",
        # "no-transform" stops anything in between from saving up the words.
        headers={"Cache-Control": "no-store, no-transform", "X-Accel-Buffering": "no"},
    )


def _run(bind: Engine | Connection, user_id: UUID, work: Work, send: Send) -> None:
    """Runs apart from the web request, so an answer is saved even if the student leaves."""
    try:
        with Session(bind) as session:
            act_as(session, user_id)
            session.commit()
            send({"type": "done"} | work(session, send))
    except AppError as error:
        send({"type": "error", "code": error.code, "message": error.message})
    except Exception as error:
        # Only the kind of error, because the details could contain what the student wrote.
        log.error("An answer failed: %s", type(error).__name__)
        send({"type": "error", "code": "ai_no_answer", "message": gateway.NO_ANSWER.message})


async def _lines(bind: Engine | Connection, user_id: UUID, work: Work) -> AsyncIterator[str]:
    loop = asyncio.get_running_loop()
    events: asyncio.Queue[dict[str, Any]] = asyncio.Queue()

    def send(event: dict[str, Any]) -> None:
        with suppress(RuntimeError):  # the server is closing, so nobody is listening
            loop.call_soon_threadsafe(events.put_nowait, event)

    writers.submit(_run, bind, user_id, work, send)
    while True:
        try:
            event = await asyncio.wait_for(events.get(), STILL_HERE)
        except TimeoutError:
            yield "\n"
            continue
        yield json.dumps(event) + "\n"
        if event["type"] != "text":
            return
