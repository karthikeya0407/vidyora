from collections.abc import Iterator
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from vidyora.core.database import get_session
from vidyora.core.settings import Settings
from vidyora.main import create_app


@pytest.fixture
def session() -> MagicMock:
    return MagicMock()


@pytest.fixture
def client(session: MagicMock) -> Iterator[TestClient]:
    app = create_app()
    app.dependency_overrides[get_session] = lambda: session
    with TestClient(app) as client:
        yield client


def test_live_does_not_touch_the_database(client: TestClient, session: MagicMock) -> None:
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    session.scalar.assert_not_called()


def test_database_failure_is_reported_without_leaking_details(
    client: TestClient, session: MagicMock
) -> None:
    session.scalar.side_effect = OperationalError("SELECT 1", {}, Exception("password=hunter2"))
    response = client.get("/health/ready")
    assert response.status_code == 503
    assert response.json() == {"status": "unavailable", "database": "unavailable"}


def test_missing_migration_is_reported(client: TestClient, session: MagicMock) -> None:
    session.scalar.return_value = None
    response = client.get("/health/ready")
    assert response.status_code == 503
    assert response.json()["database"] == "needs_migration"


def test_password_is_hidden_when_settings_are_printed() -> None:
    settings = Settings(postgres_user="u", postgres_password="hunter2", postgres_db="d")
    assert "hunter2" not in repr(settings)
    assert "hunter2" not in str(settings.database_url)


def test_api_docs_are_off_in_production(monkeypatch: pytest.MonkeyPatch) -> None:
    production = Settings(
        environment="production",
        postgres_user="u",
        postgres_password="p",
        postgres_db="d",
        public_url="https://vidyora.example",
        smtp_username="mailer",
        proxy_secret="s" * 32,
        postgres_sslmode="require",
    )
    monkeypatch.setattr("vidyora.main.get_settings", lambda: production)
    client = TestClient(create_app(), headers={"x-vidyora-proxy": "s" * 32})
    assert client.get("/docs").status_code == 404
    assert client.get("/openapi.json").status_code == 404
