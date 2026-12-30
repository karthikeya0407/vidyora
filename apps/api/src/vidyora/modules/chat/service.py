"""Chats with the AI, inside the limits and only with the student's permission."""

import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, selectinload, undefer

from vidyora.core.errors import AppError
from vidyora.modules.ai import gateway
from vidyora.modules.ai.gateway import AI, COMPANY, SetAside
from vidyora.modules.ai.shapes import Picture, Reply, Turn
from vidyora.modules.ai.stream import Listener
from vidyora.modules.careers import service as careers
from vidyora.modules.careers.models import Career, CareerFact
from vidyora.modules.careers.schemas import FactOutput
from vidyora.modules.chat import prompt, settings
from vidyora.modules.chat.facts_tag import FactsFilter
from vidyora.modules.chat.models import AIPermission, Chat, ChatPage, ChatSettings, ChatTurn
from vidyora.modules.chat.prompt import Earlier, KnownCareer
from vidyora.modules.chat.schemas import (
    MOST_PAGES,
    AgainInput,
    ChatFact,
    ChatHome,
    ChatOutput,
    ChatSummary,
    MessageInput,
    PagesOutput,
    SettingsInput,
    TurnOutput,
    Way,
)
from vidyora.modules.pdfs import service as pdfs
from vidyora.modules.pdfs.models import Pdf
from vidyora.modules.profiles.service import get_profile
from vidyora.modules.roadmaps.service import get_roadmap, steps_for

CHATS_SHOWN = 100
# Letters of the chat so far that are sent with each question. It keeps long chats affordable.
MOST_REMEMBERED = 30_000
MOST_CAREERS = 4

NOT_AGREED = AppError(403, "ai_not_agreed", "Turn on the AI before you ask.")
PAGES_NOT_AGREED = AppError(
    403, "pdf_pages_not_agreed", "Agree to show PDF pages to the AI before you send them."
)
PHOTOS_NOT_AGREED = AppError(
    403, "photos_not_agreed", "Agree to show photos to the AI before you send them."
)
NO_PHOTO = AppError(404, "photo_not_found", "This photo no longer exists.")
ANSWER_CHANGED = AppError(
    409, "answer_changed", "This chat has changed. Open it again to see the newest messages."
)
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


@dataclass(frozen=True)
class Prepared:
    """Everything needed to write one answer after the web request has been checked."""

    user_id: UUID
    chat_id: UUID | None
    question: str
    way: Way | None
    instructions: str
    turns: list[Turn]
    fact_ids: list[str]
    budget: SetAside | None
    # New pictures to save with this question, and the PDF if they are its pages.
    new_pictures: tuple[Picture, ...] = ()
    pdf_id: UUID | None = None
    # The answer to replace, when the student asks for another one.
    again: UUID | None = None


def find_permission(session: Session, user_id: UUID, lock: bool = False) -> AIPermission | None:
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


def _pages_of(turn: ChatTurn) -> PagesOutput | None:
    pdf = turn.pages[0].pdf if turn.pages else None
    if pdf is None:
        return None
    return PagesOutput(pdf_id=pdf.id, title=pdf.title, pages=[one.page for one in turn.pages])


def get_home(session: Session, user_id: UUID, ai: AI) -> ChatHome:
    chats = session.scalars(
        select(Chat)
        .where(Chat.user_id == user_id)
        .order_by(Chat.updated_at.desc(), Chat.id.desc())
        .limit(CHATS_SHOWN)
    )
    chosen = settings.read(session, user_id)
    permission = find_permission(session, user_id)
    return ChatHome(
        available=ai.available,
        practice=ai.practice,
        company=COMPANY,
        agreed=permission is not None,
        agreed_to_pdf_pages=bool(permission and permission.pdf_pages_agreed_at),
        agreed_to_photos=bool(permission and permission.photos_agreed_at),
        about_you=[
            *prompt.about(get_profile(session, user_id), get_roadmap(session, user_id)),
            *settings.about(session, user_id, chosen),
        ],
        settings=chosen,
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
                stopped=turn.stopped,
                helpful=turn.helpful,
                facts=[facts[name] for name in turn.facts if name in facts],
                pdf=_pages_of(turn),
                photos=[one.page for one in turn.pages if one.pdf_id is None],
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
            set_={
                "company": COMPANY,
                "agreed_at": func.now(),
                "pdf_pages_agreed_at": None,
                "photos_agreed_at": None,
            },
            where=AIPermission.company != COMPANY,
        )
    )
    session.commit()


def allow_pdf_pages(session: Session, user_id: UUID) -> None:
    permission = find_permission(session, user_id, lock=True)
    if permission is None:
        raise NOT_AGREED
    permission.pdf_pages_agreed_at = permission.pdf_pages_agreed_at or func.now()
    session.commit()


def allow_photos(session: Session, user_id: UUID) -> None:
    permission = find_permission(session, user_id, lock=True)
    if permission is None:
        raise NOT_AGREED
    permission.photos_agreed_at = permission.photos_agreed_at or func.now()
    session.commit()


def get_photo(session: Session, user_id: UUID, turn_id: UUID, number: int) -> bytes:
    photo = session.scalar(
        select(ChatPage.picture).where(
            ChatPage.turn_id == turn_id,
            ChatPage.page == number,
            ChatPage.user_id == user_id,
            ChatPage.pdf_id.is_(None),
        )
    )
    if photo is None:
        raise NO_PHOTO
    return photo


def turn_off(session: Session, user_id: UUID) -> None:
    """Withdraws permission and deletes every chat and setting. Writing and feedback stay."""
    session.execute(delete(AIPermission).where(AIPermission.user_id == user_id))
    session.execute(delete(Chat).where(Chat.user_id == user_id))
    session.execute(delete(ChatSettings).where(ChatSettings.user_id == user_id))
    session.commit()


def change_settings(session: Session, user_id: UUID, data: SettingsInput) -> None:
    # The lock means that turning the AI off at the same moment still deletes everything.
    if find_permission(session, user_id, lock=True) is None:
        raise NOT_AGREED
    settings.save(session, user_id, share_results=data.share_results, notes=data.notes)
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


def _pictures(session: Session, turn: ChatTurn) -> tuple[Picture, ...]:
    pages = session.scalars(
        select(ChatPage)
        .where(ChatPage.turn_id == turn.id, ChatPage.user_id == turn.user_id)
        .options(undefer(ChatPage.picture))
        .order_by(ChatPage.page)
    )
    return tuple(Picture("Page" if one.pdf_id else "Photo", one.page, one.picture) for one in pages)


def _remembered(
    session: Session, turns: Sequence[ChatTurn], practice: bool, room_for_pages: int
) -> list[Earlier]:
    """The latest part of the chat that fits. The real AI never sees practice answers."""
    pairs: list[Earlier] = []
    room = MOST_REMEMBERED
    for turn in reversed(turns):
        if turn.practice and not practice:
            continue
        room -= len(turn.question) + len(turn.answer)
        if room < 0 and pairs:  # the latest answer is always remembered
            break
        question = turn.question
        pictures: tuple[Picture, ...] = ()
        if turn.pages:
            room_for_pages -= len(turn.pages)
            if room_for_pages >= 0:
                pictures = _pictures(session, turn)
            else:
                kind = "pages" if turn.pages[0].pdf_id else "photos"
                numbers = ", ".join(str(one.page) for one in turn.pages)
                question += f"\n\n(I showed you {kind} here that you no longer see: {numbers}.)"
        pairs.append(Earlier(question, turn.answer, pictures))
    return pairs[::-1]


def prepare(session: Session, user_id: UUID, ai: AI, data: MessageInput) -> Prepared:
    turns = _find(session, user_id, data.chat_id).turns if data.chat_id else []
    new = (
        tuple(Picture("Page", one.page, one.picture) for one in data.pdf.pages) if data.pdf else ()
    )
    if data.pdf:
        permission = find_permission(session, user_id)
        if permission and permission.pdf_pages_agreed_at is None:
            raise PAGES_NOT_AGREED
        pdfs.get(session, user_id, data.pdf.pdf_id)  # it must be their own
    if data.photos:
        permission = find_permission(session, user_id)
        if permission and permission.photos_agreed_at is None:
            raise PHOTOS_NOT_AGREED
        new = tuple(Picture("Photo", number, one) for number, one in enumerate(data.photos, 1))
    return _prepare(
        session,
        user_id,
        ai,
        data.chat_id,
        turns,
        data.text,
        data.way,
        pictures=new,
        pdf_id=data.pdf.pdf_id if data.pdf else None,
    )


def prepare_again(
    session: Session, user_id: UUID, ai: AI, chat_id: UUID, data: AgainInput
) -> Prepared:
    """Only the last answer can be replaced, because later messages build on the others."""
    turns = _find(session, user_id, chat_id).turns
    last = turns[-1] if turns else None
    if last is None or last.id != data.turn_id:
        raise ANSWER_CHANGED
    # The AI sees its first answer, so that the new one is different. It never sees a sample.
    question = last.question if last.practice else prompt.AGAIN
    earlier = turns[:-1] if last.practice else turns
    pictures = _pictures(session, last) if last.practice else ()
    return _prepare(
        session,
        user_id,
        ai,
        chat_id,
        earlier,
        question,
        data.way,
        again=last.id,
        pictures=pictures,
    )


def _prepare(
    session: Session,
    user_id: UUID,
    ai: AI,
    chat_id: UUID | None,
    before: Sequence[ChatTurn],
    question: str,
    way: Way | None,
    again: UUID | None = None,
    pictures: tuple[Picture, ...] = (),
    pdf_id: UUID | None = None,
) -> Prepared:
    """Checks everything that could stop an answer, so problems appear before the first word."""
    if not ai.available:
        raise gateway.UNAVAILABLE
    if find_permission(session, user_id) is None:
        raise NOT_AGREED
    earlier = _remembered(session, before, ai.practice, MOST_PAGES - len(pictures))
    profile, roadmap = get_profile(session, user_id), get_roadmap(session, user_id)
    known, titles = known_careers(
        session,
        roadmap.career.slug if roadmap.career else None,
        profile.place.country_code,
        [question, *(one.question for one in reversed(earlier))],
    )
    every_picture = [*pictures, *(picture for one in earlier for picture in one.pictures)]
    instructions = prompt.instructions(known, titles, every_picture)
    lines = [
        *prompt.about(profile, roadmap),
        *settings.about(session, user_id, settings.read(session, user_id)),
    ]
    turns = prompt.turns(lines, earlier, question, way, pictures)

    if pictures and again is None:
        pdfs.check_space(session, user_id, sum(len(one.jpeg) for one in pictures))

    # There is no limit per student. The monthly budget is what stops the costs.
    budget = gateway.set_aside(session, ai, instructions, turns)
    fact_ids = [f"{career.slug}/{fact.key}" for career in known for fact in career.facts]
    return Prepared(
        user_id,
        chat_id,
        question,
        way,
        instructions,
        turns,
        fact_ids,
        budget,
        pictures,
        pdf_id,
        again,
    )


def write_answer(session: Session, ai: AI, job: Prepared, listener: Listener) -> dict[str, Any]:
    facts = FactsFilter()
    answer, finished = "", True
    stopped: dict[str, Any] | None = None
    # After a stop we still read to the end, because only the end tells us the real cost.
    for part in gateway.write(
        session, ai, job.budget, job.instructions, job.turns, PRACTICE_ANSWER
    ):
        if isinstance(part, Reply):
            finished = part.ending == "finished"
        elif stopped is None and (shown := facts.add(part).replace("\x00", "")):
            if listener.say(shown):
                answer += shown
                continue
            # Stopping a second try keeps the first answer.
            keep = bool(answer.strip()) and job.again is None
            stopped = {"chat_id": _save(session, ai, job, answer, stopped=True) if keep else None}
            listener.send({"type": "done"} | stopped)
    if stopped:
        return stopped
    rest, named = facts.finish()
    if rest:
        answer += rest
        listener.say(rest)
    if not answer.strip():
        raise gateway.NO_ANSWER
    return {"chat_id": _save(session, ai, job, answer, named, finished)}


def _save(
    session: Session,
    ai: AI,
    job: Prepared,
    answer: str,
    named: Sequence[str] = (),
    finished: bool = True,
    stopped: bool = False,
) -> str:
    """Saves the answer and returns the chat's id."""
    # The student may have turned the AI off, deleted the chat or left VIDYORA meanwhile.
    if find_permission(session, job.user_id, lock=True) is None:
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
    chat_id = str(chat.id)
    settings.save(session, job.user_id, way=job.way)
    if job.again:
        turn = _find_turn(session, job.user_id, job.again)
    else:
        turn = ChatTurn(chat_id=chat.id, user_id=job.user_id, question=job.question)
        if job.pdf_id is None or _still_there(session, job.pdf_id):
            turn.pages = [
                ChatPage(
                    page=one.number,
                    user_id=job.user_id,
                    pdf_id=job.pdf_id,
                    picture=one.jpeg,
                )
                for one in job.new_pictures
            ]
        session.add(turn)
    turn.answer = answer.strip()
    turn.facts = [name for name in job.fact_ids if name in named]
    turn.practice = ai.practice
    turn.finished = finished
    turn.stopped = stopped
    turn.helpful = None
    session.commit()
    return chat_id


def _still_there(session: Session, pdf_id: UUID) -> bool:
    """Keeps the PDF from being deleted until the answer is saved."""
    query = select(Pdf.id).where(Pdf.id == pdf_id).with_for_update(read=True)
    return session.scalar(query) is not None


def _find_turn(session: Session, user_id: UUID, turn_id: UUID) -> ChatTurn:
    turn = session.scalar(
        select(ChatTurn).where(ChatTurn.id == turn_id, ChatTurn.user_id == user_id)
    )
    if turn is None:
        raise NO_CHAT
    return turn


def rate(session: Session, user_id: UUID, turn_id: UUID, helpful: bool | None) -> None:
    _find_turn(session, user_id, turn_id).helpful = helpful
    session.commit()


def all_chats(session: Session, user_id: UUID) -> Sequence[Chat]:
    return session.scalars(
        select(Chat)
        .where(Chat.user_id == user_id)
        .options(selectinload(Chat.turns))
        .order_by(Chat.created_at, Chat.id)
    ).all()
