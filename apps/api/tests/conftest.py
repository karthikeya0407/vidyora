"""Shared test tools. Database tests use a temporary database, never your real one."""

import re
from collections.abc import Callable, Iterator
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import URL, Engine, create_engine, text

from vidyora.core.database import Base, get_engine
from vidyora.core.mail import Mail, get_mailer
from vidyora.core.prepare_database import APP_ROLE, ensure_app_role
from vidyora.core.settings import get_settings
from vidyora.main import create_app

SITE = "http://localhost:3100"
PASSWORD = "maple river candle"


def alembic_config(url: URL) -> Config:
    config = Config(Path(__file__).resolve().parents[1] / "alembic.ini")
    config.attributes["database_url"] = url
    return config


@pytest.fixture(scope="session")
def make_database() -> Iterator[Callable[[], URL]]:
    main_url = get_settings().database_url
    admin = create_engine(main_url, isolation_level="AUTOCOMMIT")
    names: list[str] = []

    def make() -> URL:
        name = f"vidyora_test_{uuid4().hex[:12]}"
        with admin.connect() as connection:
            connection.execute(text(f'CREATE DATABASE "{name}"'))
        names.append(name)
        return main_url.set(database=name)

    yield make
    with admin.connect() as connection:
        for name in names:
            connection.execute(text(f'DROP DATABASE "{name}" WITH (FORCE)'))
    admin.dispose()


@pytest.fixture(scope="session")
def migrated_engine(make_database: Callable[[], URL]) -> Iterator[Engine]:
    url = make_database()
    command.upgrade(alembic_config(url), "head")
    engine = create_engine(url)
    yield engine
    engine.dispose()


@pytest.fixture
def engine(migrated_engine: Engine) -> Engine:
    """An empty database for each test."""
    tables = ", ".join(table.name for table in Base.metadata.sorted_tables)
    with migrated_engine.begin() as connection:
        connection.execute(text(f"TRUNCATE {tables} CASCADE"))
    return migrated_engine


@pytest.fixture(scope="session")
def restricted_engine(migrated_engine: Engine) -> Iterator[Engine]:
    password = get_settings().app_db_password.get_secret_value()
    ensure_app_role(migrated_engine, password)
    engine = create_engine(migrated_engine.url.set(username=APP_ROLE, password=password))
    yield engine
    engine.dispose()


@pytest.fixture
def app_engine(restricted_engine: Engine, engine: Engine) -> Engine:
    """The same database, seen with the backend's restricted account."""
    return restricted_engine


class Inbox:
    """Keeps emails in memory so tests can open the links."""

    def __init__(self) -> None:
        self.mails: list[Mail] = []

    def send(self, mail: Mail) -> None:
        self.mails.append(mail)

    def last_token(self) -> str:
        match = re.search(r"#(\S+)", self.mails[-1].text)
        assert match, "the last email has no link"
        return match.group(1)


@pytest.fixture
def inbox() -> Inbox:
    return Inbox()


@pytest.fixture
def new_client(app_engine: Engine, inbox: Inbox) -> Iterator[Callable[[], TestClient]]:
    """Each call is like opening VIDYORA in another browser."""
    app = create_app()
    app.dependency_overrides[get_engine] = lambda: app_engine
    app.dependency_overrides[get_mailer] = lambda: inbox
    clients: list[TestClient] = []

    def make() -> TestClient:
        client = TestClient(app, headers={"origin": SITE})
        clients.append(client)
        return client

    yield make
    for client in clients:
        client.close()


@pytest.fixture
def client(new_client: Callable[[], TestClient]) -> TestClient:
    return new_client()


@pytest.fixture
def make_member(new_client: Callable[[], TestClient], inbox: Inbox) -> Callable[[str], TestClient]:
    """Creates a confirmed account and returns a browser logged in to it."""

    def make(email: str) -> TestClient:
        client = new_client()
        data = {"display_name": "A", "email": email, "password": PASSWORD}
        client.post("/auth/register", json=data | {"birth_date": "2000-01-15"})
        login = {"token": inbox.last_token(), "password": PASSWORD}
        assert client.post("/auth/verify-email", json=login).status_code == 200
        return client

    return make
