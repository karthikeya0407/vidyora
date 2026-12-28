"""Database connection shared by the whole backend."""

from collections.abc import Iterator
from functools import lru_cache
from typing import Annotated, Any
from uuid import UUID

from fastapi import Depends
from sqlalchemy import Connection, Engine, MetaData, create_engine, event, text
from sqlalchemy.orm import DeclarativeBase, Session

from vidyora.core.settings import get_settings


class Base(DeclarativeBase):
    """Every database table class inherits from this."""

    # Predictable names make later database changes reliable.
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(table_name)s_%(column_0_name)s",
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
            "pk": "pk_%(table_name)s",
        }
    )


@lru_cache
def get_engine() -> Engine:
    return create_engine(
        get_settings().database_url,
        pool_pre_ping=True,  # replaces connections that died, e.g. after a database restart
        pool_timeout=3,
        # A free database sleeps when nobody uses it, and needs a moment to wake up.
        connect_args={"connect_timeout": 10 if get_settings().environment == "production" else 3},
    )


def get_session(engine: Annotated[Engine, Depends(get_engine)]) -> Iterator[Session]:
    """Gives a request its own database session and closes it afterwards."""
    with Session(engine) as session:
        yield session


def _tell_database(connection: Connection, user_id: str) -> None:
    connection.execute(text("SELECT set_config('app.user_id', :id, true)"), {"id": user_id})


@event.listens_for(Session, "after_begin")
def _identify_each_transaction(session: Session, _transaction: Any, connection: Connection) -> None:
    if user_id := session.info.get("user_id"):
        _tell_database(connection, user_id)


def act_as(session: Session, user_id: UUID) -> None:
    """Tells PostgreSQL who is asking, so it can hide every other student's rows."""
    session.info["user_id"] = str(user_id)
    _tell_database(session.connection(), str(user_id))
