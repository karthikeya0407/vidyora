"""Reads the official websites every three hours: python -m vidyora.modules.news.worker

It runs apart from the backend, so a slow or broken website never slows a student down. It sends
nothing about VIDYORA or its students.
"""

import logging
import time
import zlib
from collections.abc import Callable
from datetime import UTC, datetime
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from sqlalchemy import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from vidyora.core.database import get_engine
from vidyora.modules.news.service import is_due, note_visit, save
from vidyora.modules.news.sources import SOURCES, Source, read_page

LARGEST = 8_000_000  # bytes. NTA's page is over 2 million.
LOOK_AGAIN = 600  # seconds
log = logging.getLogger("vidyora.news")


def unpack(body: bytes) -> str:
    """NTA sometimes sends its page compressed without being asked."""
    if body.startswith(b"\x1f\x8b"):
        # The limit stops a small file from growing until it fills the memory.
        body = zlib.decompressobj(wbits=31).decompress(body, LARGEST + 1)
    if len(body) > LARGEST:
        raise ValueError("too large")
    return body.decode("utf-8", errors="replace")


def download(source: Source) -> str:
    request = Request(source.address, headers={"User-Agent": "student-news-reader/1.0"})  # noqa: S310
    with urlopen(request, timeout=30) as answer:  # noqa: S310 (only the fixed https addresses)
        address = urlsplit(answer.url)
        if address.scheme != "https" or address.hostname not in source.hosts:
            raise ValueError("sent to another website")
        body: bytes = answer.read(LARGEST + 1)
    return unpack(body)


def visit(engine: Engine, now: datetime, get: Callable[[Source], str] = download) -> None:
    """Visits each website that is due. One that fails keeps its old news."""
    for source in SOURCES:
        with Session(engine) as session:
            if not is_due(session, source, now):
                continue
        try:
            found = read_page(source, get(source))
            if not found:
                raise ValueError("no news found, so the page may have changed")
        except Exception as problem:  # any website can fail in any way, and the others must go on
            log.warning("%s: %s: %s", source.id, type(problem).__name__, problem)
            found = []
        with Session(engine) as session:
            if found:
                save(session, source, found, now)
                log.info("%s: read %s titles", source.id, len(found))
            note_visit(session, source, now, worked=bool(found))
            session.commit()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    while True:
        try:
            visit(get_engine(), datetime.now(UTC))
        except SQLAlchemyError as problem:
            log.warning("database: %s", type(problem).__name__)
        time.sleep(LOOK_AGAIN)


if __name__ == "__main__":
    main()
