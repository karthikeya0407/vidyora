"""People can download, correct and delete what we hold about them."""

from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from tests.conftest import PASSWORD, Inbox
from vidyora.core.database import Base

pytestmark = pytest.mark.integration

MakeMember = Callable[[str], TestClient]


@pytest.fixture
def asha(make_member: MakeMember) -> TestClient:
    client = make_member("asha@example.com")
    client.put("/profile/goal", json={"goal": "Wildlife vet", "interests": ["Birds"]})
    client.put("/profile/skills", json={"difficulties": ["Chemistry"]})
    return client


def delete_account(client: TestClient, password: str = PASSWORD) -> Any:
    return client.post("/privacy/delete-account", json={"password": password})


def counts(engine: Engine) -> dict[str, int]:
    with engine.connect() as connection:
        return {
            table.name: connection.execute(text(f"SELECT count(*) FROM {table.name}")).scalar_one()
            for table in Base.metadata.sorted_tables
        }


def test_download_contains_everything_except_secrets(asha: TestClient, engine: Engine) -> None:
    response = asha.get("/privacy/export")
    assert "attachment" in response.headers["content-disposition"]
    data = response.json()
    assert data["account"]["email"] == "asha@example.com"
    assert data["profile"] == asha.get("/profile").json()
    assert len(data["current_logins"]) == 1
    assert [event["action"] for event in data["account_activity"]] == [
        "registered",
        "email_verified",
    ]
    with engine.connect() as connection:
        secrets = connection.execute(
            text("SELECT password_hash FROM users UNION SELECT token_hash FROM sessions")
        ).scalars()
        assert not [secret for secret in secrets if secret in response.text]


def test_download_has_only_your_own_data(asha: TestClient, make_member: MakeMember) -> None:
    ravi = make_member("ravi@example.com")
    text_ = ravi.get("/privacy/export").text
    assert "asha@example.com" not in text_
    assert "Wildlife vet" not in text_


def test_no_table_about_people_is_forgotten() -> None:
    """If this fails, add the new table to privacy.service.export, then to this list."""
    about_people = {
        table.name
        for table in Base.metadata.sorted_tables
        if any(key.column.table.name == "users" for key in table.foreign_keys)
    }
    in_the_download = {
        "sessions",
        "audit_events",
        "student_profiles",
        "career_goals",
        "profile_items",
        "step_progress",
        "ai_permissions",
        "chats",
        "chat_turns",
        "chat_pages",
        "chat_settings",
        "saved_resources",
        "saved_scholarships",
        "pdfs",
        "pdf_files",
        "pdf_notes",
        "practice_tests",
        "writings",
        "plan_days",
        "plan_tasks",
        "plan_breaks",
        "plan_settings",
        "resumes",
        "project_works",
    }
    only_temporary_secrets = {"email_tokens"}
    assert about_people == in_the_download | only_temporary_secrets


def test_name_can_be_corrected(asha: TestClient) -> None:
    assert asha.put("/privacy/name", json={"display_name": " आशा "}).status_code == 204
    assert asha.get("/auth/me").json()["display_name"] == "आशा"
    assert asha.put("/privacy/name", json={"display_name": "<b>"}).status_code == 422


def test_deletion_removes_the_person_and_nobody_else(
    asha: TestClient, make_member: MakeMember, inbox: Inbox, engine: Engine
) -> None:
    ravi = make_member("ravi@example.com")
    ravi.put("/profile/goal", json={"goal": "Lawyer"})
    asha.post("/auth/forgot-password", json={"email": "asha@example.com"})

    response = delete_account(asha)
    assert response.status_code == 204
    assert "deleted" in inbox.mails[-1].subject

    left = counts(engine)
    # Only Ravi's rows remain in each table.
    assert left["users"] == left["sessions"] == left["student_profiles"] == 1
    assert left["career_goals"] == 1
    assert left["profile_items"] == left["email_tokens"] == 0
    assert ravi.get("/profile").json()["goal"]["goal"] == "Lawyer"

    assert asha.get("/auth/me").status_code == 401
    login = {"email": "asha@example.com", "password": PASSWORD}
    assert asha.post("/auth/login", json=login).status_code == 401
    with engine.connect() as connection:
        actions = connection.execute(
            text("SELECT action FROM audit_events WHERE user_id IS NULL ORDER BY id")
        ).scalars()
        assert list(actions)[-1] == "account_deleted"


def test_every_device_stops_working_after_deletion(
    asha: TestClient, new_client: Callable[[], TestClient]
) -> None:
    phone = new_client()
    login = {"email": "asha@example.com", "password": PASSWORD}
    assert phone.post("/auth/login", json=login).status_code == 200
    delete_account(asha)
    assert phone.get("/profile").status_code == 401


def test_the_same_email_can_start_again_with_nothing_left(
    asha: TestClient, make_member: MakeMember
) -> None:
    delete_account(asha)
    again = make_member("asha@example.com")
    assert again.get("/profile").json()["goal"]["goal"] is None


def test_deletion_needs_the_password_and_guessing_is_limited(asha: TestClient) -> None:
    codes = [delete_account(asha, f"wrong {n}").status_code for n in range(11)]
    assert codes == [401] * 10 + [429]
    assert delete_account(asha).status_code == 429
    assert asha.get("/auth/me").status_code == 200


def test_visitors_and_other_websites_are_refused(
    asha: TestClient, new_client: Callable[[], TestClient]
) -> None:
    visitor = new_client()
    assert visitor.get("/privacy/export").status_code == 401
    assert delete_account(visitor).status_code == 401
    asha.headers["origin"] = "https://evil.example"
    assert delete_account(asha).status_code == 403
