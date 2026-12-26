"""The only way VIDYORA talks to an AI. It keeps to the monthly limit and records the cost.

Without a key there is no AI. While building, features then show practice answers. In
production they are switched off instead, so nobody can mistake a practice answer for advice.
"""

import logging
from dataclasses import dataclass
from datetime import UTC, date, datetime
from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from pydantic import BaseModel, ValidationError
from sqlalchemy import update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from vidyora.core.errors import AppError
from vidyora.core.settings import get_settings
from vidyora.modules.ai.claude import Claude
from vidyora.modules.ai.models import AISpending
from vidyora.modules.ai.shapes import Model, ModelFailed, Reply, Turn

# The company that receives what students ask. Changing it means asking students again.
COMPANY = "Anthropic"

log = logging.getLogger("vidyora.ai")


@dataclass(frozen=True)
class AI:
    model: Model | None
    practice: bool
    monthly_limit: int  # in billionths of a US dollar

    @property
    def available(self) -> bool:
        return self.model is not None or self.practice


@lru_cache
def get_ai() -> AI:
    settings = get_settings()
    key = settings.ai_api_key.get_secret_value()
    return AI(
        model=Claude(key) if key else None,
        practice=not key and settings.environment != "production",
        monthly_limit=round(settings.ai_monthly_limit_usd * 1_000_000_000),
    )


ActiveAI = Annotated[AI, Depends(get_ai)]

UNAVAILABLE = AppError(503, "ai_unavailable", "AI advice is not available right now.")
MONTH_IS_FULL = AppError(
    503,
    "ai_month_full",
    "AI advice has reached its limit for this month. Your roadmap still works.",
)
NO_ANSWER = AppError(
    502, "ai_no_answer", "The AI could not answer just now. Try again in a minute."
)
DECLINED = AppError(
    422,
    "ai_declined",
    "The AI would not answer that. Try asking about your studies or your roadmap.",
)


def _set_aside(session: Session, month: date, amount: int, limit: int) -> bool:
    """Takes the highest possible cost off the budget before asking, so it cannot be overspent."""
    if amount > limit:
        return False
    statement = (
        insert(AISpending)
        .values(month=month, nanodollars=amount, calls=1)
        .on_conflict_do_update(
            index_elements=[AISpending.month],
            set_={
                "nanodollars": AISpending.nanodollars + amount,
                "calls": AISpending.calls + 1,
            },
            where=AISpending.nanodollars + amount <= limit,
        )
        .returning(AISpending.month)
    )
    allowed = session.execute(statement).first() is not None
    session.commit()
    return allowed


def _correct(session: Session, month: date, difference: int, reply: Reply | None = None) -> None:
    """Replaces the amount set aside with the real cost."""
    session.execute(
        update(AISpending)
        .where(AISpending.month == month)
        .values(
            nanodollars=AISpending.nanodollars + difference,
            input_tokens=AISpending.input_tokens + (reply.input_tokens if reply else 0),
            output_tokens=AISpending.output_tokens + (reply.output_tokens if reply else 0),
        )
    )
    session.commit()


def ask[Shape: BaseModel](
    session: Session, ai: AI, instructions: str, turns: list[Turn], practice_answer: Shape
) -> Shape:
    """Returns an answer with the same shape as the practice answer.

    This saves the session first, so no database connection is held while the AI is writing.
    """
    session.commit()
    if ai.model is None:
        if ai.practice:
            return practice_answer
        raise UNAVAILABLE

    month = datetime.now(UTC).date().replace(day=1)
    set_aside = ai.model.most_it_can_cost(instructions, turns)
    if not _set_aside(session, month, set_aside, ai.monthly_limit):
        log.warning("The monthly AI limit has been reached")
        raise MONTH_IS_FULL
    try:
        reply = ai.model.reply(instructions, turns, type(practice_answer))
    except ModelFailed as error:
        # Logs say what went wrong, never what a student wrote.
        log.warning("The AI did not reply: %s", error)
        if not error.may_have_cost:
            _correct(session, month, -set_aside)
        raise NO_ANSWER from None
    _correct(session, month, ai.model.cost(reply) - set_aside, reply)
    if reply.declined:
        raise DECLINED
    try:
        return type(practice_answer).model_validate_json(reply.text)
    except ValidationError:
        log.warning("The AI's answer was cut off or had the wrong shape")
        raise NO_ANSWER from None
