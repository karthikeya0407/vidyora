"""Slows down guessing and stops our emails being used to pester people."""

from dataclasses import dataclass
from datetime import timedelta
from ipaddress import IPv6Address, ip_address

from sqlalchemy import case, delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from vidyora.core.settings import get_settings
from vidyora.modules.identity.models import RateLimit
from vidyora.modules.identity.tokens import fingerprint


@dataclass(frozen=True)
class Limit:
    name: str
    attempts: int
    window: timedelta

    def key(self, subject: str) -> str:
        return fingerprint(f"{self.name}:{subject}")


PASSWORD_TRIES = Limit("password", 10, timedelta(minutes=15))
# Counted for one email address from everywhere, for guesses that come from many connections.
PASSWORD_TRIES_FROM_ANYWHERE = Limit("password-anywhere", 60, timedelta(minutes=15))
ACCOUNT_EMAILS = Limit("email", 3, timedelta(hours=1))
ACCOUNT_EMAILS_A_DAY = Limit("email-day", 6, timedelta(days=1))
# A whole college can share one internet address, so these are much higher.
PASSWORD_TRIES_FROM_ADDRESS = Limit("password-address", 100, timedelta(minutes=15))
ACCOUNT_EMAILS_FROM_ADDRESS = Limit("email-address", 60, timedelta(hours=1))
ACCOUNT_EMAILS_FROM_ADDRESS_A_DAY = Limit("email-address-day", 100, timedelta(days=1))
# New accounts cannot use up the emails that existing students need to choose a new password.
# The rest is for "changed" and "deleted" messages.
EMAILS = get_settings().emails_a_day
NEW_ACCOUNT_EMAILS = Limit("all-new-accounts", EMAILS * 60 // 100, timedelta(days=1))
RESET_EMAILS = Limit("all-resets", EMAILS * 25 // 100, timedelta(days=1))
EVERYONE = "everyone"
PDF_UPLOADS = Limit("pdf", 50, timedelta(days=1))
# Far more than anyone studies in a day. They stop a program from filling the database.
PDF_NOTES = Limit("pdf-note", 300, timedelta(days=1))
WRITINGS = Limit("writing", 40, timedelta(days=1))
TESTS = Limit("test", 100, timedelta(days=1))


def allow(session: Session, limit: Limit, subject: str) -> bool:
    """Counts one attempt and says whether it is within the limit. Saves immediately."""
    now = func.now()
    session.execute(delete(RateLimit).where(RateLimit.resets_at < now))
    new = insert(RateLimit).values(
        key_hash=limit.key(subject), attempts=1, resets_at=now + limit.window
    )
    # One database step, so many simultaneous guesses cannot slip past the counter.
    statement = new.on_conflict_do_update(
        index_elements=[RateLimit.key_hash],
        set_={
            "attempts": case((RateLimit.resets_at < now, 1), else_=RateLimit.attempts + 1),
            "resets_at": case(
                (RateLimit.resets_at < now, new.excluded.resets_at), else_=RateLimit.resets_at
            ),
        },
    ).returning(RateLimit.attempts)
    attempts = session.execute(statement).scalar_one()
    session.commit()
    return attempts <= limit.attempts


def is_used_up(session: Session, limit: Limit, subject: str) -> bool:
    """Looks without counting."""
    attempts = session.scalar(
        select(RateLimit.attempts).where(
            RateLimit.key_hash == limit.key(subject), RateLimit.resets_at >= func.now()
        )
    )
    return (attempts or 0) >= limit.attempts


def allow_email(session: Session, email: str, everyone: Limit) -> bool:
    """Counts one email to this address. The last part protects all of VIDYORA's emails."""
    return (
        allow(session, ACCOUNT_EMAILS, email)
        and allow(session, ACCOUNT_EMAILS_A_DAY, email)
        and allow(session, everyone, EVERYONE)
    )


def allow_password(session: Session, email: str, address: str | None) -> bool:
    """Wrong guesses from one connection do not lock out the real person on another one."""
    return allow(session, PASSWORD_TRIES, _who(email, address)) and allow(
        session, PASSWORD_TRIES_FROM_ANYWHERE, email
    )


def clear_password(session: Session, email: str, address: str | None) -> None:
    clear(session, PASSWORD_TRIES, _who(email, address))
    clear(session, PASSWORD_TRIES_FROM_ANYWHERE, email)


def _who(email: str, address: str | None) -> str:
    known = _known(address)
    return f"{email} {known}" if known else email


def clear(session: Session, limit: Limit, subject: str) -> None:
    session.execute(delete(RateLimit).where(RateLimit.key_hash == limit.key(subject)))


def allow_address(session: Session, limit: Limit, address: str | None) -> bool:
    """Counts tries from one internet connection. Without an address there is nothing to count."""
    known = _known(address)
    return known is None or allow(session, limit, known)


def _known(address: str | None) -> str | None:
    try:
        visitor = ip_address(address or "")
    except ValueError:
        return None
    # One home gets a whole block of the newer addresses, so the block counts as one.
    return visitor.exploded[:19] if isinstance(visitor, IPv6Address) else str(visitor)
