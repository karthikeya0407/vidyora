"""Checks the database structure against real PostgreSQL."""

from collections.abc import Callable

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import URL, Engine, create_engine, text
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


def test_earlier_questions_become_chats(make_database: Callable[[], URL]) -> None:
    url = make_database()
    config = alembic_config(url)
    engine = create_engine(url)
    user = "00000000-0000-0000-0000-000000000001"
    try:
        command.upgrade(config, "0006")
        with engine.begin() as connection:
            for statement in [
                "INSERT INTO users (id, email, display_name, password_hash, adult_confirmed_at)"
                " VALUES (:user, 'a@example.com', 'A', 'x', now())",
                "INSERT INTO ai_permissions (user_id, company) VALUES (:user, 'Anthropic')",
                "INSERT INTO advice_entries"
                " (id, user_id, career_slug, question, answer, fact_keys, practice)"
                " VALUES (:user, :user, 'doctor', E'What\nis NEET?', 'An exam.', '{neet}', true)",
            ]:
                connection.execute(text(statement), {"user": user})
        command.upgrade(config, "head")
        with engine.connect() as connection:
            row = connection.execute(
                text(
                    "SELECT title, question, answer, facts, practice, finished"
                    " FROM chats JOIN chat_turns ON chat_id = chats.id"
                )
            ).one()
            permissions = connection.execute(text("SELECT count(*) FROM ai_permissions")).scalar()
        assert tuple(row) == (
            "What is NEET?", "What\nis NEET?", "An exam.", ["doctor/neet"], True, True,
        )  # fmt: skip
        assert permissions == 0  # a chat shares more, so everyone is asked again
    finally:
        engine.dispose()


def test_migrations_match_the_code(migrated_engine: Engine) -> None:
    with migrated_engine.connect() as connection:
        assert compare_metadata(MigrationContext.configure(connection), Base.metadata) == []
