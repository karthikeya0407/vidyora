"""Slows down guessing and stops our emails being used to pester people."""

from dataclasses import dataclass
from datetime import timedelta
from ipaddress import IPv6Address, ip_address

from sqlalchemy import case, delete, func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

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
ACCOUNT_EMAILS = Limit("email", 3, timedelta(hours=1))
# A whole college can share one internet address, so these are much higher.
PASSWORD_TRIES_FROM_ADDRESS = Limit("password-address", 100, timedelta(minutes=15))
ACCOUNT_EMAILS_FROM_ADDRESS = Limit("email-address", 60, timedelta(hours=1))
PDF_UPLOADS = Limit("pdf", 50, timedelta(days=1))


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


def clear(session: Session, limit: Limit, subject: str) -> None:
    session.execute(delete(RateLimit).where(RateLimit.key_hash == limit.key(subject)))


def allow_address(session: Session, limit: Limit, address: str | None) -> bool:
    """Counts tries from one internet connection. Without an address there is nothing to count."""
    try:
        visitor = ip_address(address or "")
    except ValueError:
        return True
    # One home gets a whole block of the newer addresses, so the block counts as one.
    known = visitor.exploded[:19] if isinstance(visitor, IPv6Address) else str(visitor)
    return allow(session, limit, known)
