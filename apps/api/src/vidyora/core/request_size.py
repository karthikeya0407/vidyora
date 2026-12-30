"""Stops very large requests from filling the memory, also before anyone has logged in."""

import asyncio
import json
from collections import Counter
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import UUID

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from vidyora.core.errors import AppError

KB = 1024
MB = 1024 * KB
USUAL = 256 * KB  # the longest essay or resume needs far less
ACCOUNT_PAGES = 10 * KB
MOST_AT_ONCE = 40 * MB  # everything that is arriving at the same moment, for all visitors together

TOO_LARGE = (413, "too_large", "This is too large to send.")
BUSY = (503, "busy", "VIDYORA is very busy. Try again in a minute.")

FILES_AT_ONCE = 2  # for one student, so that nobody keeps everyone else waiting
LONGEST = 120  # seconds for one file

ONE_BY_ONE = AppError(429, "files_arriving", "Two files are still being sent. Wait for them first.")
TOO_SLOW = AppError(408, "too_slow", "Sending this took too long. Try a better connection.")

_arriving: Counter[UUID] = Counter()


@asynccontextmanager
async def one_more_file(user_id: UUID) -> AsyncIterator[None]:
    """Around reading a large request from someone who is logged in."""
    if _arriving[user_id] >= FILES_AT_ONCE:
        raise ONE_BY_ONE
    _arriving[user_id] += 1
    try:
        async with asyncio.timeout(LONGEST):
            yield
    except TimeoutError:
        raise TOO_SLOW from None
    finally:
        _arriving[user_id] -= 1
        if not _arriving[user_id]:
            del _arriving[user_id]


class RequestSize:
    """Counts the bytes as they arrive, because a visitor can lie about how many will come."""

    def __init__(self, app: ASGIApp, larger: dict[str, int]) -> None:
        self.app = app
        self.larger = larger  # addresses that may receive more, and how much
        self.arriving = 0

    def _limit(self, path: str) -> int:
        return self.larger.get(path, ACCOUNT_PAGES if path.startswith("/auth/") else USUAL)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        limit = self._limit(scope["path"])
        announced = dict(scope["headers"]).get(b"content-length", b"0")
        if announced.isdigit() and int(announced) > limit:
            await _refuse(send, TOO_LARGE)
            return

        size = 0
        refused = answering = False

        async def count(message: Message) -> Message:
            nonlocal size, refused
            if message["type"] != "http.request" or answering:
                return message
            length = len(message.get("body", b""))
            size += length
            self.arriving += length
            problem = TOO_LARGE if size > limit else BUSY if self.arriving > MOST_AT_ONCE else None
            if problem is None:
                return message
            refused = True
            await _refuse(send, problem)
            return {"type": "http.disconnect"}

        async def counted_receive() -> Message:
            return {"type": "http.disconnect"} if refused else await count(await receive())

        async def watched_send(message: Message) -> None:
            nonlocal answering, size
            if refused:
                return
            if not answering:  # the request has been read, so it no longer counts
                answering = True
                self.arriving -= size
                size = 0
            await send(message)

        try:
            await self.app(scope, counted_receive, watched_send)
        except Exception:
            if not refused:  # otherwise it only noticed that we stopped listening
                raise
        finally:
            self.arriving -= size


async def _refuse(send: Send, problem: tuple[int, str, str]) -> None:
    status, code, message = problem
    body = json.dumps({"code": code, "message": message}).encode()
    headers = [
        (b"content-type", b"application/json"),
        (b"content-length", str(len(body)).encode()),
        (b"cache-control", b"no-store"),
        (b"connection", b"close"),
    ]
    await send({"type": "http.response.start", "status": status, "headers": headers})
    await send({"type": "http.response.body", "body": body})
