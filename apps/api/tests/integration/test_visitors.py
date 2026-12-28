"""Behind our website: who may reach the backend, and tries counted by internet connection."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import Engine

from tests.conftest import PASSWORD, SITE, Inbox
from vidyora.core.database import get_engine
from vidyora.core.mail import get_mailer
from vidyora.core.settings import get_settings
from vidyora.main import create_app
from vidyora.modules.identity.rate_limits import PASSWORD_TRIES_FROM_ADDRESS

pytestmark = pytest.mark.integration

SECRET = "s" * 32


@pytest.fixture
def site(app_engine: Engine, inbox: Inbox, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    settings = get_settings().model_copy(update={"proxy_secret": SecretStr(SECRET)})
    monkeypatch.setattr("vidyora.main.get_settings", lambda: settings)
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_engine] = lambda: app_engine
    app.dependency_overrides[get_mailer] = lambda: inbox
    with TestClient(app, headers={"origin": SITE}) as client:
        yield client


def try_login(client: TestClient, number: int, address: str) -> int:
    return client.post(
        "/auth/login",
        json={"email": f"p{number}@example.com", "password": PASSWORD},
        headers={"x-vidyora-proxy": SECRET, "x-vidyora-visitor": address},
    ).status_code


def test_only_our_website_reaches_the_backend(site: TestClient) -> None:
    assert site.get("/health/live").status_code == 200
    assert site.get("/health/ready").status_code == 403
    assert site.get("/auth/me", headers={"x-vidyora-proxy": "wrong"}).status_code == 403
    assert site.get("/auth/me", headers={"x-vidyora-proxy": SECRET}).status_code == 401


def test_guessing_for_many_people_from_one_connection_is_stopped(
    site: TestClient,
) -> None:
    object.__setattr__(PASSWORD_TRIES_FROM_ADDRESS, "attempts", 3)
    try:
        assert [try_login(site, n, "203.0.113.7") for n in range(4)] == [401, 401, 401, 429]
        assert try_login(site, 5, "203.0.113.8") == 401
        # One home has a whole block of the newer addresses.
        block = [try_login(site, n, f"2001:db8:1:2::{n}") for n in range(6, 10)]
        assert block == [401, 401, 401, 429]
        assert try_login(site, 11, "2001:db8:1:3::1") == 401
        assert try_login(site, 12, "nonsense") == 401
    finally:
        object.__setattr__(PASSWORD_TRIES_FROM_ADDRESS, "attempts", 100)


def test_an_address_is_not_believed_without_the_secret(client: TestClient) -> None:
    object.__setattr__(PASSWORD_TRIES_FROM_ADDRESS, "attempts", 1)
    try:
        assert [try_login(client, n, "203.0.113.7") for n in range(3)] == [401, 401, 401]
    finally:
        object.__setattr__(PASSWORD_TRIES_FROM_ADDRESS, "attempts", 100)
