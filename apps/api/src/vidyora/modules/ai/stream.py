"""Sends an answer to the browser while the AI is still writing it."""

import asyncio
import json
import logging
from collections.abc import AsyncIterator, Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, suppress
from threading import Lock
from time import monotonic
from typing import Any
from uuid import UUID, uuid4

from fastapi.responses import StreamingResponse
from sqlalchemy import Connection, Engine
from sqlalchemy.orm import Session

from vidyora.core.database import act_as
from vidyora.core.errors import AppError
from vidyora.modules.ai import gateway

log = logging.getLogger("vidyora.ai")

# Answers are written here, apart from the web requests, so they never slow down other pages.
writers = ThreadPoolExecutor(32, thread_name_prefix="answer")
MOST_AT_ONCE = 2  # answers for one student, so nobody can take the AI away from everyone else
LONGEST = 600  # seconds after which an answer no longer counts, in case its end was missed
STILL_HERE = 10  # seconds of silence before we send an empty line to keep the connection open


class Listener:
    """The student who is reading one answer. They can stop it at any moment."""

    def __init__(self, user_id: UUID) -> None:
        self.user_id = user_id
        self._loop = asyncio.get_running_loop()
        self._events: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
        # Stopping and speaking happen in different threads.
        self._lock = Lock()
        self._stopped = False
        self._heard_something = False

    def say(self, text: str) -> bool:
        """Shows the next words. False means that the student has stopped the answer."""
        with self._lock:
            if not self._stopped:
                self._heard_something = True
                self.send({"type": "text", "text": text})
            return not self._stopped

    def stop(self) -> None:
        with self._lock:
            self._stopped = True
            if not self._heard_something:  # there is nothing to keep, so nobody has to wait
                self.send({"type": "done", "chat_id": None})

    def send(self, event: dict[str, Any]) -> None:
        with suppress(RuntimeError):  # the server is closing, so nobody is listening
            self._loop.call_soon_threadsafe(self._events.put_nowait, event)

    async def lines(self) -> AsyncIterator[str]:
        while True:
            try:
                event = await asyncio.wait_for(self._events.get(), STILL_HERE)
            except TimeoutError:
                yield "\n"
                continue
            yield json.dumps(event) + "\n"
            if event["type"] in ("done", "error"):
                return


# Writes one answer with its own database session, and returns what "done" should tell.
Work = Callable[[Session, Listener], dict[str, Any]]

# Only this process knows them. With several backend processes, "stop" must reach the right one.
_listeners: dict[UUID, Listener] = {}


def stop(user_id: UUID, answer_id: UUID) -> None:
    """Does nothing if the answer has already ended or belongs to somebody else."""
    listener = _listeners.get(answer_id)
    if listener and listener.user_id == user_id:
        listener.stop()


# When each student's running answers began.
_running: dict[UUID, list[float]] = {}
_running_lock = Lock()

WAIT = AppError(
    429, "answers_running", "Two answers are still being written. Wait until one is finished."
)


@contextmanager
def one_more_answer(user_id: UUID) -> Iterator[None]:
    """Counts an answer before it costs anything. It counts until "_run" has finished it."""
    now = monotonic()
    with _running_lock:
        running = [began for began in _running.get(user_id, []) if began > now - LONGEST]
        if len(running) >= MOST_AT_ONCE:
            raise WAIT
        _running[user_id] = [*running, now]
    try:
        yield
    except BaseException:
        _one_less_answer(user_id)
        raise


def _one_less_answer(user_id: UUID) -> None:
    with _running_lock:
        rest = _running.get(user_id, [])[1:]
        if rest:
            _running[user_id] = rest
        else:
            _running.pop(user_id, None)


def answer_in_pieces(bind: Engine | Connection, user_id: UUID, work: Work) -> StreamingResponse:
    """The answer arrives as lines of JSON: "started", many "text", then "done" or "error"."""
    return StreamingResponse(
        _lines(bind, user_id, work),
        media_type="application/x-ndjson",
        # "no-transform" stops anything in between from saving up the words.
        headers={"Cache-Control": "no-store, no-transform", "X-Accel-Buffering": "no"},
    )


async def _lines(bind: Engine | Connection, user_id: UUID, work: Work) -> AsyncIterator[str]:
    answer_id, listener = uuid4(), Listener(user_id)
    _listeners[answer_id] = listener
    listener.send({"type": "started", "answer_id": str(answer_id)})
    writers.submit(_run, bind, answer_id, listener, work)
    async for line in listener.lines():
        yield line


def _run(bind: Engine | Connection, answer_id: UUID, listener: Listener, work: Work) -> None:
    """Runs apart from the web request, so an answer is saved even if the student leaves."""
    try:
        with Session(bind) as session:
            act_as(session, listener.user_id)
            session.commit()
            listener.send({"type": "done"} | work(session, listener))
    except AppError as error:
        listener.send({"type": "error", "code": error.code, "message": error.message})
    except Exception as error:
        # Only the kind of error, because the details could contain what the student wrote.
        log.error("An answer failed: %s", type(error).__name__)
        no_answer = gateway.NO_ANSWER
        listener.send({"type": "error", "code": no_answer.code, "message": no_answer.message})
    finally:
        _listeners.pop(answer_id, None)
        _one_less_answer(listener.user_id)
