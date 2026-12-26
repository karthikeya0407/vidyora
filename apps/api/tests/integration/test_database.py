"""Runs against real PostgreSQL, in a separate database that is created and removed each time."""

from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import URL, create_engine, text
from sqlalchemy.orm import Session

from vidyora.core.settings import get_settings
from vidyora.modules.system.service import check_readiness

pytestmark = pytest.mark.integration
API_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def test_database_url() -> Iterator[URL]:
    main_url = get_settings().database_url
    name = f"vidyora_test_{uuid4().hex[:12]}"
    admin = create_engine(main_url, isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(f'CREATE DATABASE "{name}"'))
    try:
        yield main_url.set(database=name)
    finally:
        with admin.connect() as connection:
            connection.execute(text(f'DROP DATABASE "{name}" WITH (FORCE)'))
        admin.dispose()


def test_migrations_apply_and_reverse(test_database_url: URL) -> None:
    config = Config(API_ROOT / "alembic.ini")
    config.attributes["database_url"] = test_database_url
    engine = create_engine(test_database_url)
    try:
        with Session(engine) as session:
            assert check_readiness(session).database == "needs_migration"
        command.upgrade(config, "head")
        with Session(engine) as session:
            assert check_readiness(session).status == "ok"
        command.downgrade(config, "base")
        with Session(engine) as session:
            assert check_readiness(session).database == "needs_migration"
    finally:
        engine.dispose()
