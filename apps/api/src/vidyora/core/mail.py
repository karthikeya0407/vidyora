"""Sends email. In development, Mailpit catches every message so nothing really goes out."""

import json
import logging
import smtplib
from dataclasses import dataclass
from email.message import EmailMessage
from email.utils import parseaddr
from typing import Annotated, Protocol
from urllib.request import Request, urlopen

from fastapi import Depends

from vidyora.core.settings import Settings, get_settings

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Mail:
    to: str
    subject: str
    text: str


class Mailer(Protocol):
    def send(self, mail: Mail) -> None: ...


class SmtpMailer:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def send(self, mail: Mail) -> None:
        message = EmailMessage()
        message["From"] = self.settings.mail_from
        message["To"] = mail.to
        message["Subject"] = mail.subject
        message.set_content(mail.text)
        try:
            with smtplib.SMTP(self.settings.smtp_host, self.settings.smtp_port, timeout=10) as smtp:
                if self.settings.smtp_username:
                    smtp.starttls()
                    smtp.login(
                        self.settings.smtp_username, self.settings.smtp_password.get_secret_value()
                    )
                smtp.send_message(message)
        except (OSError, smtplib.SMTPException) as error:
            # The address and links are private, so only the kind of failure is logged.
            logger.error("Email could not be sent: %s", type(error).__name__)


class BrevoMailer:
    """Sends over an ordinary secure web address, which free hosts do not block."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def send(self, mail: Mail) -> None:
        name, address = parseaddr(self.settings.mail_from)
        request = Request(
            "https://api.brevo.com/v3/smtp/email",
            data=json.dumps(
                {
                    "sender": {"name": name or "VIDYORA", "email": address},
                    "to": [{"email": mail.to}],
                    "subject": mail.subject,
                    "textContent": mail.text,
                }
            ).encode(),
            headers={
                "api-key": self.settings.brevo_api_key.get_secret_value(),
                "content-type": "application/json",
                "accept": "application/json",
            },
        )
        try:
            with urlopen(request, timeout=10):  # noqa: S310 (only the fixed https address)
                pass
        except OSError as error:
            logger.error("Email could not be sent: %s", type(error).__name__)


def get_mailer(settings: Annotated[Settings, Depends(get_settings)]) -> Mailer:
    if settings.brevo_api_key.get_secret_value():
        return BrevoMailer(settings)
    return SmtpMailer(settings)
