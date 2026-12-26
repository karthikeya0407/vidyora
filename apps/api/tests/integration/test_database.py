"""Checks the database structure against real PostgreSQL."""

from collections.abc import Callable

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import URL, Engine, create_engine
from sqlalchemy.orm import Session

from tests.conftest import alembic_config
from vidyora.core.database import Base
from vidyora.modules.system.service import check_readiness

pytestmark = pytest.mark.integration


def test_migrations_apply_and_reverse(make_database: Callable[[], URL]) -> None:
    url = make_database()
    config = alembic_config(url)
    engine = create_engine(url)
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


def test_migrations_match_the_code(migrated_engine: Engine) -> None:
    with migrated_engine.connect() as connection:
        assert compare_metadata(MigrationContext.configure(connection), Base.metadata) == []
