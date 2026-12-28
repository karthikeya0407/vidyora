import json
from datetime import date
from io import BytesIO
from typing import Any
from urllib.error import URLError

import pytest
from pydantic import ValidationError

from vidyora.core.mail import Mail, get_mailer
from vidyora.core.settings import Settings
from vidyora.modules.identity.passwords import make_hasher
from vidyora.modules.identity.service import age_on


@pytest.mark.parametrize(
    ("birth", "today", "age"),
    [
        (date(2008, 12, 27), date(2026, 12, 26), 17),
        (date(2008, 12, 26), date(2026, 12, 26), 18),
        (date(2008, 2, 29), date(2026, 2, 28), 17),
        (date(2008, 2, 29), date(2026, 3, 1), 18),
    ],
)
def test_age(birth: date, today: date, age: int) -> None:
    assert age_on(birth, today) == age


def test_passwords_survive_a_change_of_protection() -> None:
    light, full = make_hasher(True), make_hasher(False)
    assert "m=19456,t=2,p=1" in light.hash("maple river candle")
    assert full.verify(light.hash("maple river candle"), "maple river candle")
    assert light.verify(full.hash("maple river candle"), "maple river candle")


READY: dict[str, Any] = {
    "environment": "production",
    "postgres_user": "u",
    "postgres_password": "p",
    "postgres_db": "d",
    "public_url": "https://vidyora.example",
    "brevo_api_key": "k",
    "proxy_secret": "s" * 32,
    "postgres_sslmode": "require",
}


@pytest.mark.parametrize(
    ("setting", "unsafe", "message"),
    [
        ("public_url", "http://vidyora.example", "https"),
        ("brevo_api_key", "", "BREVO_API_KEY"),
        ("proxy_secret", "short", "PROXY_SECRET"),
        ("postgres_sslmode", "prefer", "POSTGRES_SSLMODE"),
    ],
)
def test_production_refuses_unsafe_settings(setting: str, unsafe: str, message: str) -> None:
    Settings(**READY)
    with pytest.raises(ValidationError, match=message):
        Settings(**READY | {setting: unsafe})


def test_brevo_gets_the_email_and_a_failure_keeps_the_address_private(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    asked: list[Any] = []

    def answer(request: Any, timeout: int) -> Any:
        asked.append(request)
        if len(asked) == 2:
            raise URLError("asha@example.com")
        return BytesIO()

    monkeypatch.setattr("vidyora.core.mail.urlopen", answer)
    mailer = get_mailer(Settings(**READY | {"mail_from": "VIDYORA <hello@vidyora.example>"}))
    mailer.send(Mail("asha@example.com", "Hello", "Words"))
    mailer.send(Mail("asha@example.com", "Hello", "Words"))
    assert asked[0].full_url == "https://api.brevo.com/v3/smtp/email"
    assert json.loads(asked[0].data) == {
        "sender": {"name": "VIDYORA", "email": "hello@vidyora.example"},
        "to": [{"email": "asha@example.com"}],
        "subject": "Hello",
        "textContent": "Words",
    }
    assert "could not be sent" in caplog.text
    assert "asha" not in caplog.text
