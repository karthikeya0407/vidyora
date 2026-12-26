"""Slows down guessing and stops our emails being used to pester people."""

from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy import case, delete, func, select, update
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
PDF_UPLOADS = Limit("pdf", 50, timedelta(days=1))
CHAT_MESSAGES = Limit("chat", 20, timedelta(days=1))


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


def left(session: Session, limit: Limit, subject: str) -> int:
    used = session.scalar(
        select(RateLimit.attempts).where(
            RateLimit.key_hash == limit.key(subject), RateLimit.resets_at >= func.now()
        )
    )
    return max(0, limit.attempts - (used or 0))


def give_back(session: Session, limit: Limit, subject: str) -> None:
    """Takes back one counted attempt, when the failure was ours. Saves immediately."""
    session.execute(
        update(RateLimit)
        .where(RateLimit.key_hash == limit.key(subject), RateLimit.attempts > 0)
        .values(attempts=RateLimit.attempts - 1)
    )
    session.commit()
