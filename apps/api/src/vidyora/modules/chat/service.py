"""Chats with the AI, inside the limits and only with the student's permission."""

import logging
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from sqlalchemy import Connection, Engine, delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, selectinload

from vidyora.core.database import act_as
from vidyora.core.errors import AppError
from vidyora.modules.ai import gateway
from vidyora.modules.ai.gateway import AI, COMPANY, SetAside
from vidyora.modules.ai.shapes import Reply, Turn
from vidyora.modules.careers import service as careers
from vidyora.modules.careers.models import Career, CareerFact
from vidyora.modules.careers.schemas import FactOutput
from vidyora.modules.chat import prompt
from vidyora.modules.chat.facts_tag import FactsFilter
from vidyora.modules.chat.models import AIPermission, Chat, ChatTurn
from vidyora.modules.chat.prompt import KnownCareer
from vidyora.modules.chat.schemas import (
    ChatFact,
    ChatHome,
    ChatOutput,
    ChatSummary,
    TurnOutput,
)
from vidyora.modules.identity.rate_limits import CHAT_MESSAGES, allow, give_back, left
from vidyora.modules.profiles.service import get_profile
from vidyora.modules.roadmaps.service import get_roadmap, steps_for

CHATS_SHOWN = 100
# Letters of the chat so far that are sent with each question. It keeps long chats affordable.
MOST_REMEMBERED = 30_000
MOST_CAREERS = 4

NOT_AGREED = AppError(403, "ai_not_agreed", "Turn on the AI before you ask.")
NO_CHAT = AppError(404, "chat_not_found", "This chat no longer exists.")

PRACTICE_ANSWER = """\
**This is a practice answer.** No AI wrote it, and your message was not sent anywhere.

Once the real AI is connected, it can teach with:

- steps and examples
- maths, such as $$x = \\frac{-b \\pm \\sqrt{b^2 - 4ac}}{2a}$$
- code

```python
print("Hello, VIDYORA")
```
"""

log = logging.getLogger("vidyora.chat")
Send = Callable[[dict[str, Any]], None]


@dataclass(frozen=True)
class Prepared:
    """Everything needed to write one answer after the web request has been checked."""

    user_id: UUID
    chat_id: UUID | None
    question: str
    instructions: str
    turns: list[Turn]
    fact_ids: list[str]
    budget: SetAside | None


def _permission(session: Session, user_id: UUID, lock: bool = False) -> AIPermission | None:
    query = select(AIPermission).where(
        AIPermission.user_id == user_id, AIPermission.company == COMPANY
    )
    return session.scalar(query.with_for_update() if lock else query)


def _find(session: Session, user_id: UUID, chat_id: UUID, lock: bool = False) -> Chat:
    query = select(Chat).where(Chat.id == chat_id, Chat.user_id == user_id)
    chat = session.scalar(query.with_for_update() if lock else query)
    if chat is None:
        raise NO_CHAT
    return chat


def get_home(session: Session, user_id: UUID, ai: AI) -> ChatHome:
    chats = session.scalars(
        select(Chat)
        .where(Chat.user_id == user_id)
        .order_by(Chat.updated_at.desc(), Chat.id.desc())
        .limit(CHATS_SHOWN)
    )
    return ChatHome(
        available=ai.available,
        practice=ai.practice,
        company=COMPANY,
        agreed=_permission(session, user_id) is not None,
        messages_a_day=CHAT_MESSAGES.attempts,
        left_today=left(session, CHAT_MESSAGES, str(user_id)),
        about_you=prompt.about(get_profile(session, user_id), get_roadmap(session, user_id)),
        chats=[ChatSummary.model_validate(chat) for chat in chats],
    )


def get_chat(session: Session, user_id: UUID, chat_id: UUID) -> ChatOutput:
    chat = _find(session, user_id, chat_id)
    slugs = {fact.split("/")[0] for turn in chat.turns for fact in turn.facts}
    titles = {slug: career.title for slug in slugs if (career := session.get(Career, slug))}
    facts = {
        f"{fact.career_slug}/{fact.key}": ChatFact(
            career=titles[fact.career_slug], **FactOutput.model_validate(fact).model_dump()
        )
        for fact in session.scalars(select(CareerFact).where(CareerFact.career_slug.in_(slugs)))
    }
    return ChatOutput(
        id=chat.id,
        title=chat.title,
        turns=[
            TurnOutput(
                id=turn.id,
                question=turn.question,
                answer=turn.answer,
                practice=turn.practice,
                finished=turn.finished,
                facts=[facts[name] for name in turn.facts if name in facts],
            )
            for turn in chat.turns
        ],
    )


def delete_chat(session: Session, user_id: UUID, chat_id: UUID) -> None:
    session.delete(_find(session, user_id, chat_id))
    session.commit()


def turn_on(session: Session, user_id: UUID) -> None:
    session.execute(
        insert(AIPermission)
        .values(user_id=user_id, company=COMPANY)
        .on_conflict_do_update(
            index_elements=[AIPermission.user_id],
            set_={"company": COMPANY, "agreed_at": func.now()},
            where=AIPermission.company != COMPANY,
        )
    )
    session.commit()


def turn_off(session: Session, user_id: UUID) -> None:
    """Withdraws permission and deletes every chat."""
    session.execute(delete(AIPermission).where(AIPermission.user_id == user_id))
    session.execute(delete(Chat).where(Chat.user_id == user_id))
    session.commit()


def _is_mentioned(career: Career, text: str) -> bool:
    for name in (career.title, *career.other_names):
        # Short names such as "CA" must be typed in capitals, or every "ca" would match.
        flags = re.IGNORECASE if len(name) > 3 else 0
        if re.search(rf"\b{re.escape(name)}s?\b", text, flags):
            return True
    return False


def known_careers(
    session: Session, goal: str | None, home: str | None, texts: Sequence[str]
) -> tuple[list[KnownCareer], list[str]]:
    """The goal and the careers this chat mentions, newest first, and every career's title."""
    every = careers.search(session, "")
    chosen = [career for career in every if career.slug == goal]
    for text in texts:
        chosen += [career for career in every if _is_mentioned(career, text)]
    known = [
        KnownCareer(
            slug=career.slug,
            title=career.title,
            facts=[FactOutput.model_validate(fact) for fact in steps_for(career, home)],
            not_confirmed=career.not_confirmed,
        )
        for career in list(dict.fromkeys(chosen))[:MOST_CAREERS]
    ]
    return known, [career.title for career in every]


def _remembered(chat: Chat, practice: bool) -> list[tuple[str, str]]:
    """The latest part of the chat that fits. The real AI never sees practice answers."""
    pairs: list[tuple[str, str]] = []
    room = MOST_REMEMBERED
    for turn in reversed(chat.turns):
        if turn.practice and not practice:
            continue
        room -= len(turn.question) + len(turn.answer)
        if room < 0 and pairs:  # the latest answer is always remembered
            break
        pairs.append((turn.question, turn.answer))
    return pairs[::-1]


def prepare(
    session: Session, user_id: UUID, ai: AI, chat_id: UUID | None, question: str
) -> Prepared:
    """Checks everything that could stop an answer, so problems appear before the first word."""
    if not ai.available:
        raise gateway.UNAVAILABLE
    if _permission(session, user_id) is None:
        raise NOT_AGREED
    earlier = _remembered(_find(session, user_id, chat_id), ai.practice) if chat_id else []
    profile, roadmap = get_profile(session, user_id), get_roadmap(session, user_id)
    known, titles = known_careers(
        session,
        roadmap.career.slug if roadmap.career else None,
        profile.place.country_code,
        [question, *(asked for asked, _ in reversed(earlier))],
    )
    instructions = prompt.instructions(known, titles)
    turns = prompt.turns(prompt.about(profile, roadmap), earlier, question)

    if not allow(session, CHAT_MESSAGES, str(user_id)):
        raise AppError(
            429, "too_many_messages", "You have used all your messages for now. Try tomorrow."
        )
    try:
        budget = gateway.set_aside(session, ai, instructions, turns)
    except AppError:
        give_back(session, CHAT_MESSAGES, str(user_id))
        raise
    fact_ids = [f"{career.slug}/{fact.key}" for career in known for fact in career.facts]
    return Prepared(user_id, chat_id, question, instructions, turns, fact_ids, budget)


def write_answer(bind: Engine | Connection, ai: AI, job: Prepared, send: Send) -> None:
    """Runs apart from the web request, so an answer is saved even if the student leaves."""
    try:
        with Session(bind) as session:
            act_as(session, job.user_id)
            session.commit()
            send({"type": "done", "chat_id": str(_write(session, ai, job, send))})
    except AppError as error:
        send({"type": "error", "code": error.code, "message": error.message})
    except Exception as error:
        # Only the kind of error, because the details could contain what the student wrote.
        log.error("An answer failed: %s", type(error).__name__)
        send({"type": "error", "code": "ai_no_answer", "message": gateway.NO_ANSWER.message})


def _write(session: Session, ai: AI, job: Prepared, send: Send) -> UUID:
    facts = FactsFilter()
    answer, finished = "", True
    try:
        for part in gateway.write(
            session, ai, job.budget, job.instructions, job.turns, PRACTICE_ANSWER
        ):
            if isinstance(part, Reply):
                finished = part.ending == "finished"
            elif shown := facts.add(part).replace("\x00", ""):
                answer += shown
                send({"type": "text", "text": shown})
        rest, named = facts.finish()
        if rest:
            answer += rest
            send({"type": "text", "text": rest})
        if not answer.strip():
            raise gateway.NO_ANSWER
    except AppError as error:
        if error is not gateway.DECLINED:
            give_back(session, CHAT_MESSAGES, str(job.user_id))
        raise

    # The student may have turned the AI off, deleted the chat or left VIDYORA meanwhile.
    if _permission(session, job.user_id, lock=True) is None:
        raise NOT_AGREED
    if job.chat_id:
        chat = _find(session, job.user_id, job.chat_id, lock=True)
        chat.updated_at = func.now()
    else:
        title = " ".join(job.question.split())
        title = title if len(title) <= 80 else title[:79].rstrip() + "…"
        chat = Chat(user_id=job.user_id, title=title)
        session.add(chat)
        session.flush()
    chat_id = chat.id
    session.add(
        ChatTurn(
            chat_id=chat_id,
            user_id=job.user_id,
            question=job.question,
            answer=answer.strip(),
            facts=[name for name in job.fact_ids if name in named],
            practice=ai.practice,
            finished=finished,
        )
    )
    session.commit()
    return chat_id


def all_chats(session: Session, user_id: UUID) -> Sequence[Chat]:
    return session.scalars(
        select(Chat)
        .where(Chat.user_id == user_id)
        .options(selectinload(Chat.turns))
        .order_by(Chat.created_at, Chat.id)
    ).all()
