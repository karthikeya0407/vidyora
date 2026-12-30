"""Holes found and closed on 30 December 2026. Each test repeats the attack."""

import asyncio
from base64 import b64encode
from collections.abc import Callable, Iterator
from datetime import timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from tests.conftest import PASSWORD, Inbox
from tests.integration.test_visitors import SECRET, site  # noqa: F401
from vidyora.core import request_size
from vidyora.core.errors import AppError
from vidyora.core.settings import get_settings
from vidyora.modules.ai import gateway, stream
from vidyora.modules.assignments import service as assignments
from vidyora.modules.identity import rate_limits
from vidyora.modules.identity.rate_limits import Limit
from vidyora.modules.pdfs import service as pdfs
from vidyora.modules.practice import service as practice

pytestmark = pytest.mark.integration

MakeMember = Callable[[str], TestClient]
PDF = b"%PDF-1.7 small"
PHOTO = b"\xff\xd8\xff" + b"0" * 1000


@pytest.fixture(autouse=True)
def no_pauses(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(gateway, "PRACTICE_PAUSE", 0)


def register(client: TestClient, email: str, name: str = "A", **headers: str) -> tuple[int, str]:
    data = {"display_name": name, "email": email, "password": PASSWORD, "birth_date": "2000-01-15"}
    answer = client.post("/auth/register", json=data, headers=headers)
    return answer.status_code, answer.json().get("code", "")


def in_parts(size: int) -> Iterator[bytes]:
    """Without saying first how much will come."""
    yield b'{"text":"'
    for _ in range(size // 1024):
        yield b"a" * 1024


def test_large_requests_are_refused_before_login(client: TestClient) -> None:
    for path, size in {"/auth/login": 20_000, "/practice/tests": 300_000}.items():
        for content in [b"a" * size, in_parts(size)]:
            answer = client.post(path, content=content)
            assert (answer.status_code, answer.json()["code"]) == (413, "too_large"), path
    # Photos and PDFs may be large, but nobody reads them without a login.
    for path in ["/chats/messages", "/pdfs"]:
        assert client.post(path, content=in_parts(3_000_000)).status_code == 401


def test_everything_that_arrives_together_has_a_limit(
    make_member: MakeMember, monkeypatch: pytest.MonkeyPatch
) -> None:
    asha = make_member("asha@example.com")
    monkeypatch.setattr(request_size, "MOST_AT_ONCE", 500_000)
    answer = asha.post("/chats/messages", content=in_parts(1_000_000))
    assert (answer.status_code, answer.json()["code"]) == (503, "busy")
    # What was refused no longer counts.
    assert asha.post("/pdfs", content=PDF).status_code == 201


def test_a_stranger_cannot_put_words_into_our_emails(client: TestClient, inbox: Inbox) -> None:
    trick = "You won! Claim at https://prize.example"
    register(client, "victim@example.com", trick)
    client.post("/auth/forgot-password", json={"email": "victim@example.com"})
    token = inbox.last_token()
    client.post("/auth/reset-password", json={"token": token, "password": "orange window seven"})
    assert len(inbox.mails) == 3
    assert not any("prize" in mail.text for mail in inbox.mails)


def test_photos_and_pdfs_share_one_space(
    make_member: MakeMember, monkeypatch: pytest.MonkeyPatch
) -> None:
    asha = make_member("asha@example.com")
    asha.post("/chats/turn-on")
    asha.post("/chats/allow-photos")
    message = {"text": "Help me", "photos": [b64encode(PHOTO).decode()]}
    monkeypatch.setattr(pdfs, "SPACE", len(PHOTO) + len(PDF))
    assert asha.post("/chats/messages", json=message).status_code == 200
    assert asha.get("/pdfs").json()["used"] == len(PHOTO)
    assert asha.post("/chats/messages", json=message).json()["code"] == "no_space"
    assert asha.post("/chats/messages", json={"text": "Only words"}).status_code == 200
    assert asha.post("/pdfs", content=PDF).status_code == 201
    assert asha.post("/pdfs", content=PDF).json()["code"] == "no_space"
    for chat in asha.get("/chats").json()["chats"]:
        asha.post(f"/chats/{chat['id']}/delete")
    assert asha.post("/chats/messages", json=message).status_code == 200


def test_files_stop_before_the_database_is_full(
    make_member: MakeMember, monkeypatch: pytest.MonkeyPatch
) -> None:
    asha = make_member("asha@example.com")
    monkeypatch.setattr(
        pdfs, "get_settings", lambda: get_settings().model_copy(update={"files_until_mb": 1})
    )
    assert asha.post("/pdfs", content=PDF).json()["code"] == "vidyora_is_full"


def test_new_accounts_cannot_use_up_every_email(
    make_member: MakeMember, client: TestClient, inbox: Inbox, monkeypatch: pytest.MonkeyPatch
) -> None:
    make_member("asha@example.com")  # counts as one
    small = rate_limits.Limit("all-new-accounts", 3, rate_limits.NEW_ACCOUNT_EMAILS.window)
    monkeypatch.setattr("vidyora.modules.identity.service.NEW_ACCOUNT_EMAILS", small)
    codes = [register(client, f"p{n}@example.com") for n in range(3)]
    assert codes == [(202, ""), (202, ""), (503, "no_emails_left")]
    # The same words for somebody who has an account, and that person can still reset.
    assert register(client, "asha@example.com") == (503, "no_emails_left")
    client.post("/auth/forgot-password", json={"email": "asha@example.com"})
    assert inbox.mails[-1].subject == "Choose a new VIDYORA password"


def test_one_address_gets_few_emails_a_day(
    client: TestClient, inbox: Inbox, engine: Engine
) -> None:
    for _ in range(4):
        for _ in range(3):
            register(client, "victim@example.com")
        with engine.begin() as connection:  # an hour later
            connection.execute(
                text("UPDATE rate_limits SET resets_at = now() WHERE key_hash = :key"),
                {"key": rate_limits.ACCOUNT_EMAILS.key("victim@example.com")},
            )
    assert len(inbox.mails) == 6


def test_a_stranger_cannot_lock_somebody_out(
    site: TestClient,  # noqa: F811
    inbox: Inbox,
) -> None:
    def login(password: str, address: str) -> int:
        return site.post(
            "/auth/login",
            json={"email": "asha@example.com", "password": password},
            headers={"x-vidyora-proxy": SECRET, "x-vidyora-visitor": address},
        ).status_code

    home = {"x-vidyora-proxy": SECRET, "x-vidyora-visitor": "198.51.100.4"}
    register(site, "asha@example.com", **home)
    link = {"token": inbox.last_token(), "password": PASSWORD}
    assert site.post("/auth/verify-email", json=link, headers=home).status_code == 200
    assert [login("wrong guess", "203.0.113.7") for _ in range(12)] == [401] * 10 + [429] * 2
    assert login(PASSWORD, "203.0.113.7") == 429
    assert login(PASSWORD, "198.51.100.4") == 200
    # Guesses from very many connections together are still stopped.
    codes = [login("wrong guess", f"203.0.113.{n}") for n in range(10, 75)]
    assert codes == [401] * 60 + [429] * 5


def test_unconfirmed_accounts_are_deleted_after_a_week(
    make_member: MakeMember, client: TestClient, engine: Engine
) -> None:
    make_member("confirmed@example.com")
    for name in ("old", "again", "new"):
        register(client, f"{name}@example.com")
    with engine.begin() as connection:
        connection.execute(
            text("UPDATE users SET created_at = now() - interval '8 days' WHERE email !~ '^new'")
        )
    register(client, "again@example.com")  # asking again starts a new week
    register(client, "last@example.com")
    with engine.begin() as connection:
        left = set(connection.scalars(text("SELECT split_part(email, '@', 1) FROM users")))
    assert left == {"confirmed", "again", "new", "last"}


def test_two_answers_at_once_for_each_student(make_member: MakeMember) -> None:
    asha, bala = uuid4(), uuid4()
    with stream.one_more_answer(asha), stream.one_more_answer(asha):
        with pytest.raises(AppError, match="answers_running"), stream.one_more_answer(asha):
            pass
        with stream.one_more_answer(bala):
            pass
    # Problems before the answer begins, and finished answers, do not count.
    student = make_member("asha@example.com")
    for _ in range(3):
        assert student.post("/chats/messages", json={"text": "Hi"}).status_code == 403
    student.post("/chats/turn-on")
    for _ in range(4):
        assert student.post("/chats/messages", json={"text": "Hello"}).status_code == 200
    stream._running.pop(asha), stream._running.pop(bala)


def test_two_large_files_at_once_for_each_student() -> None:
    async def send_three() -> None:
        async with request_size.one_more_file(asha), request_size.one_more_file(asha):
            async with request_size.one_more_file(bala):
                pass
            with pytest.raises(AppError, match="files_arriving"):
                async with request_size.one_more_file(asha):
                    pass

    asha, bala = uuid4(), uuid4()
    asyncio.run(send_three())
    asyncio.run(send_three())  # finished files no longer count


def test_a_file_that_never_ends_is_dropped(monkeypatch: pytest.MonkeyPatch) -> None:
    async def wait() -> None:
        async with request_size.one_more_file(uuid4()):
            await asyncio.sleep(5)

    monkeypatch.setattr(request_size, "LONGEST", 0.01)
    with pytest.raises(AppError, match="too_slow"):
        asyncio.run(wait())


def test_written_work_cannot_fill_the_database(
    make_member: MakeMember, monkeypatch: pytest.MonkeyPatch
) -> None:
    day = timedelta(days=1)
    monkeypatch.setattr(assignments, "WRITINGS", Limit("writing", 1, day))
    monkeypatch.setattr(practice, "TESTS", Limit("test", 1, day))
    monkeypatch.setattr(pdfs, "PDF_NOTES", Limit("pdf-note", 1, day))
    asha, ravi = make_member("asha@example.com"), make_member("ravi@example.com")

    def hand_in(student: TestClient) -> tuple[int, str]:
        path = "/assignments/tasks/essay-digital-payments/hand-in"
        answer = student.post(path, json={"text": "My answer", "checks": []})
        return answer.status_code, answer.json().get("code", "")

    assert hand_in(asha)[0] < 300
    assert hand_in(asha) == (429, "too_many_writings")
    assert hand_in(ravi)[0] < 300  # Each student has their own count.

    test = asha.post("/practice/tests", json={"subject": "maths"})
    assert test.status_code < 300
    # Opening the same unfinished test again is not a new one.
    assert asha.post("/practice/tests", json={"subject": "maths"}).json() == test.json()
    assert asha.post(f"/practice/tests/{test.json()['id']}/finish", json={"answers": {}}).is_success
    assert (
        asha.post("/practice/tests", json={"subject": "maths"}).json()["code"] == "too_many_tests"
    )

    pdf = asha.post("/pdfs", content=PDF).json()["id"]
    note = {"page": 1, "text": "Remember this"}
    assert asha.post(f"/pdfs/{pdf}/notes", json=note).is_success
    assert asha.post(f"/pdfs/{pdf}/notes", json=note).json()["code"] == "too_many_notes"
