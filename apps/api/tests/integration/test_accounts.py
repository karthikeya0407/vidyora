"""Registration, login and the attacks they must resist."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from tests.conftest import PASSWORD, Inbox

pytestmark = pytest.mark.integration

EMAIL = "asha@example.com"
ADULT = "2000-01-15"
NewClient = Callable[[], TestClient]


def register(client: TestClient, **changes: Any) -> Any:
    data = {"display_name": "Asha", "email": EMAIL, "password": PASSWORD, "birth_date": ADULT}
    return client.post("/auth/register", json=data | changes)


def confirm(client: TestClient, inbox: Inbox, password: str = PASSWORD) -> Any:
    return client.post(
        "/auth/verify-email", json={"token": inbox.last_token(), "password": password}
    )


def login(client: TestClient, email: str = EMAIL, password: str = PASSWORD) -> Any:
    return client.post("/auth/login", json={"email": email, "password": password})


def run(engine: Engine, sql: str) -> Any:
    with engine.begin() as connection:
        return connection.execute(text(sql))


@pytest.fixture
def member(client: TestClient, inbox: Inbox) -> TestClient:
    """A browser that is logged in to a confirmed account."""
    assert register(client).status_code == 202
    assert confirm(client, inbox).status_code == 200
    return client


def test_register_confirm_logout_and_login(client: TestClient, inbox: Inbox) -> None:
    assert register(client, email="Asha@Example.com").status_code == 202
    assert client.get("/auth/me").status_code == 401
    assert confirm(client, inbox).json()["email"] == EMAIL
    assert client.get("/auth/me").json()["display_name"] == "Asha"
    assert client.post("/auth/logout").status_code == 204
    assert client.get("/auth/me").status_code == 401
    assert login(client, email="ASHA@example.com").status_code == 200
    assert client.get("/auth/me").status_code == 200


def test_under_18_is_refused_and_nothing_is_saved(
    client: TestClient, inbox: Inbox, engine: Engine
) -> None:
    almost = (datetime.now(UTC) - timedelta(days=17 * 365)).date().isoformat()
    response = register(client, birth_date=almost)
    assert response.status_code == 403
    assert response.json()["code"] == "adults_only"
    assert inbox.mails == []
    assert run(engine, "SELECT count(*) FROM users").scalar() == 0


@pytest.mark.parametrize("birth_date", ["1850-01-01", "2999-01-01"])
def test_impossible_birth_dates_are_refused(client: TestClient, birth_date: str) -> None:
    assert register(client, birth_date=birth_date).json()["code"] == "invalid_birth_date"


def test_secrets_are_not_stored_readably(member: TestClient, inbox: Inbox, engine: Engine) -> None:
    cookie = member.cookies["vidyora_session"]
    row = run(engine, "SELECT password_hash FROM users").scalar()
    assert row.startswith("$argon2id$")
    stored = run(engine, "SELECT token_hash FROM sessions").scalar()
    assert stored != cookie
    columns = run(
        engine, "SELECT column_name FROM information_schema.columns WHERE table_name = 'users'"
    )
    assert not [name for (name,) in columns if "birth" in name]


def test_cookie_is_hidden_from_scripts(client: TestClient, inbox: Inbox) -> None:
    register(client)
    header = confirm(client, inbox).headers["set-cookie"].lower()
    assert "httponly" in header
    assert "samesite=lax" in header


def test_registering_a_taken_email_looks_the_same(
    member: TestClient, new_client: NewClient, inbox: Inbox
) -> None:
    stranger = new_client()
    taken = register(stranger, password="purple stranger ladder")
    fresh = register(stranger, email="new@example.com")
    assert (taken.status_code, taken.json()) == (fresh.status_code, fresh.json())
    assert "already have" in inbox.mails[-2].subject
    assert login(new_client(), password="purple stranger ladder").status_code == 401
    assert login(new_client()).status_code == 200


def test_wrong_password_and_unknown_email_look_the_same(
    member: TestClient, new_client: NewClient
) -> None:
    wrong = login(new_client(), password="not the password")
    unknown = login(new_client(), email="nobody@example.com")
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_someone_else_cannot_prepare_an_account_for_my_email(
    new_client: NewClient, inbox: Inbox
) -> None:
    register(new_client(), password="attacker knows this")
    # The real owner clicks the link, but does not know the attacker's password.
    assert confirm(new_client(), inbox).status_code == 401
    # Registering properly replaces the attacker's attempt.
    owner = new_client()
    register(owner)
    assert confirm(owner, inbox).status_code == 200
    assert login(new_client(), password="attacker knows this").status_code == 401


def test_login_before_confirming_sends_a_new_link(client: TestClient, inbox: Inbox) -> None:
    register(client)
    response = login(client)
    assert response.json()["code"] == "email_not_confirmed"
    assert "set-cookie" not in response.headers
    assert len(inbox.mails) == 2
    assert confirm(client, inbox).status_code == 200


def test_links_work_once(client: TestClient, inbox: Inbox) -> None:
    register(client)
    assert confirm(client, inbox).status_code == 200
    assert confirm(client, inbox).json()["code"] == "bad_link"


def test_expired_link_is_refused(client: TestClient, inbox: Inbox, engine: Engine) -> None:
    register(client)
    run(engine, "UPDATE email_tokens SET expires_at = now() - interval '1 second'")
    assert confirm(client, inbox).json()["code"] == "bad_link"


def test_a_confirmation_link_cannot_reset_a_password(client: TestClient, inbox: Inbox) -> None:
    register(client)
    response = client.post(
        "/auth/reset-password",
        json={"token": inbox.last_token(), "password": "brand new sentence"},
    )
    assert response.json()["code"] == "bad_link"


def test_reset_changes_password_and_logs_out_every_device(
    member: TestClient, new_client: NewClient, inbox: Inbox
) -> None:
    visitor = new_client()
    assert visitor.post("/auth/forgot-password", json={"email": EMAIL}).status_code == 202
    data = {"token": inbox.last_token(), "password": "orange window seventeen"}
    assert visitor.post("/auth/reset-password", json=data).status_code == 204
    assert "was changed" in inbox.mails[-1].subject
    assert visitor.post("/auth/reset-password", json=data).json()["code"] == "bad_link"
    assert member.get("/auth/me").status_code == 401
    assert login(visitor).status_code == 401
    assert login(visitor, password="orange window seventeen").status_code == 200


def test_forgot_password_does_not_reveal_accounts(member: TestClient, inbox: Inbox) -> None:
    sent = len(inbox.mails)
    known = member.post("/auth/forgot-password", json={"email": EMAIL})
    unknown = member.post("/auth/forgot-password", json={"email": "nobody@example.com"})
    assert (known.status_code, known.json()) == (unknown.status_code, unknown.json())
    assert len(inbox.mails) == sent + 1


def test_guessing_is_stopped_even_with_the_right_password(
    member: TestClient, new_client: NewClient, engine: Engine
) -> None:
    attacker = new_client()
    codes = [login(attacker, password=f"wrong guess {n}").status_code for n in range(11)]
    assert codes == [401] * 10 + [429]
    assert login(new_client()).status_code == 429
    run(engine, "UPDATE rate_limits SET resets_at = now() - interval '1 second'")
    assert login(new_client()).status_code == 200


def test_simultaneous_guesses_are_all_counted(member: TestClient, new_client: NewClient) -> None:
    clients = [new_client() for _ in range(16)]
    with ThreadPoolExecutor(8) as pool:
        codes = list(pool.map(lambda c: login(c, password="wrong guess").status_code, clients))
    assert codes.count(401) == 10
    assert codes.count(429) == 6


def test_our_emails_cannot_be_used_to_pester_someone(client: TestClient, inbox: Inbox) -> None:
    responses = [register(client).status_code for _ in range(6)]
    assert responses == [202] * 6
    assert len(inbox.mails) == 3


@pytest.mark.parametrize(
    "password", ["password1234", "aaaaaaaaaaaaaaa", "123456789012", "asha12345678", "vidyora@2026!"]
)
def test_easy_passwords_are_refused(client: TestClient, password: str) -> None:
    assert register(client, password=password).json()["code"] == "weak_password"


def test_errors_never_repeat_the_password(client: TestClient) -> None:
    response = register(client, password="tooshort", email="not-an-email")
    assert response.status_code == 422
    assert set(response.json()["fields"]) == {"password", "email"}
    assert "tooshort" not in response.text


@pytest.mark.parametrize("name", ["Asha\r\nBcc: x@example.com", "<script>", "   "])
def test_dangerous_names_are_refused(client: TestClient, name: str) -> None:
    assert register(client, display_name=name).status_code == 422


@pytest.mark.parametrize("origin", ["https://evil.example", "null", None])
def test_other_websites_cannot_act_for_a_member(member: TestClient, origin: str | None) -> None:
    member.headers.pop("origin")
    headers = {"origin": origin} if origin else {}
    response = member.post("/auth/logout-everywhere", headers=headers)
    assert response.json()["code"] == "wrong_origin"
    assert member.get("/auth/me").status_code == 200


def test_people_only_see_and_end_their_own_sessions(
    member: TestClient, new_client: NewClient, inbox: Inbox
) -> None:
    ravi = new_client()
    register(ravi, email="ravi@example.com", display_name="Ravi")
    confirm(ravi, inbox)
    assert ravi.get("/auth/me").json()["display_name"] == "Ravi"
    second_device = new_client()
    login(second_device)
    assert member.post("/auth/logout-everywhere").status_code == 204
    assert second_device.get("/auth/me").status_code == 401
    assert ravi.get("/auth/me").status_code == 200


@pytest.mark.parametrize("column", ["expires_at", "last_seen_at"])
def test_old_sessions_stop_working(member: TestClient, engine: Engine, column: str) -> None:
    run(engine, f"UPDATE sessions SET {column} = now() - interval '8 days'")
    assert member.get("/auth/me").status_code == 401


def test_logging_in_again_replaces_the_old_session(member: TestClient, engine: Engine) -> None:
    old = member.cookies["vidyora_session"]
    login(member)
    assert member.cookies["vidyora_session"] != old
    assert run(engine, "SELECT count(*) FROM sessions").scalar() == 1


def test_personal_answers_are_never_cached(member: TestClient) -> None:
    assert member.get("/auth/me").headers["cache-control"] == "no-store"
