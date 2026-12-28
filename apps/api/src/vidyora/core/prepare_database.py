"""Prepares the database before the backend starts: python -m vidyora.core.prepare_database"""

from alembic import command
from alembic.config import Config
from psycopg import sql
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from vidyora.core.settings import get_settings
from vidyora.modules.careers.load import load_careers
from vidyora.modules.jobs.load import load_jobs
from vidyora.modules.library.load import load_resources

APP_ROLE = "vidyora_app"


def ensure_app_role(engine: Engine, password: str) -> None:
    """Creates the restricted account the backend uses, or updates its password."""
    if not password:
        raise SystemExit("APP_DB_PASSWORD is missing. Run scripts/setup.ps1.")
    role = sql.Identifier(APP_ROLE)
    with engine.begin() as connection:
        raw = connection.connection.driver_connection
        assert raw is not None  # noqa: S101
        # Only one process at a time, so two starting together do not collide.
        raw.execute("SELECT pg_advisory_xact_lock(7205759)")
        found = raw.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", [APP_ROLE]).fetchone()
        if not found:
            raw.execute(sql.SQL("CREATE ROLE {}").format(role))
        raw.execute(sql.SQL("ALTER ROLE {} LOGIN PASSWORD {}").format(role, sql.Literal(password)))
        # A new account has none of these powers. Hosted databases do not let us switch them off
        # by name, so we check instead, and stop if someone has given it more.
        powers = raw.execute(
            "SELECT rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls"
            " OR EXISTS (SELECT 1 FROM pg_auth_members WHERE member = pg_roles.oid)"
            " FROM pg_roles WHERE rolname = %s",
            [APP_ROLE],
        ).fetchone()
        if powers is None or powers[0]:
            raise SystemExit(f"The database account {APP_ROLE} has too many powers.")


def main() -> None:
    settings = get_settings()
    engine = create_engine(settings.database_url)
    ensure_app_role(engine, settings.app_db_password.get_secret_value())
    command.upgrade(Config("alembic.ini"), "head")
    with Session(engine) as session:
        load_careers(session)
        load_jobs(session)
        load_resources(session)
    engine.dispose()


if __name__ == "__main__":
    main()
