"""Database connection shared by the whole backend."""

from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase, Session

from vidyora.core.settings import get_settings


class Base(DeclarativeBase):
    """Every database table class will inherit from this."""


@lru_cache
def get_engine() -> Engine:
    return create_engine(
        get_settings().database_url,
        pool_pre_ping=True,  # replaces connections that died, e.g. after a database restart
        pool_timeout=3,
        connect_args={"connect_timeout": 3},
    )


def get_session() -> Iterator[Session]:
    """Gives a request its own database session and closes it afterwards."""
    with Session(get_engine()) as session:
        yield session
