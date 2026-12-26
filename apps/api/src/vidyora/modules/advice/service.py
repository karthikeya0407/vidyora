"""Asks the AI for advice, inside the limits and only with the student's permission."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from vidyora.core.errors import AppError
from vidyora.modules.advice import prompt
from vidyora.modules.advice.models import AdviceEntry, AIPermission
from vidyora.modules.advice.schemas import Advice, AdviceOutput, EntryOutput
from vidyora.modules.ai import gateway
from vidyora.modules.ai.gateway import AI, COMPANY
from vidyora.modules.ai.shapes import Turn
from vidyora.modules.careers.models import CareerFact
from vidyora.modules.careers.schemas import FactOutput
from vidyora.modules.identity.rate_limits import ADVICE_QUESTIONS, allow, give_back, left
from vidyora.modules.profiles.service import get_profile
from vidyora.modules.roadmaps.schemas import RoadmapOutput
from vidyora.modules.roadmaps.service import get_roadmap

SHOWN = 20
REMEMBERED = 3  # earlier questions sent along, so "explain that again" makes sense

NOT_AGREED = AppError(403, "ai_not_agreed", "Turn on AI advice before you ask.")


def _permission(session: Session, user_id: UUID, lock: bool = False) -> AIPermission | None:
    query = select(AIPermission).where(
        AIPermission.user_id == user_id, AIPermission.company == COMPANY
    )
    return session.scalar(query.with_for_update() if lock else query)


def _practice_answer(roadmap: RoadmapOutput) -> Advice:
    step = next((step for step in roadmap.steps if step.key == roadmap.next_key), None)
    return Advice(
        answer="This is a practice answer. No AI wrote it, and your question was not sent anywhere."
        "\n\nOnce the real AI is connected, simple advice about your question will appear here. "
        "The official facts it is about will always be shown below it.",
        fact_keys=[step.key] if step else [],
    )


def _latest(session: Session, user_id: UUID, count: int) -> Sequence[AdviceEntry]:
    return session.scalars(
        select(AdviceEntry)
        .where(AdviceEntry.user_id == user_id)
        .order_by(AdviceEntry.created_at.desc(), AdviceEntry.id.desc())
        .limit(count)
    ).all()


def get_advice(session: Session, user_id: UUID, ai: AI) -> AdviceOutput:
    entries = _latest(session, user_id, SHOWN)
    slugs = {entry.career_slug for entry in entries}
    facts = {
        (fact.career_slug, fact.key): FactOutput.model_validate(fact)
        for fact in session.scalars(select(CareerFact).where(CareerFact.career_slug.in_(slugs)))
    }
    return AdviceOutput(
        available=ai.available,
        practice=ai.practice,
        company=COMPANY,
        agreed=_permission(session, user_id) is not None,
        questions_a_day=ADVICE_QUESTIONS.attempts,
        left_today=left(session, ADVICE_QUESTIONS, str(user_id)),
        about_you=prompt.about(get_profile(session, user_id), get_roadmap(session, user_id)),
        entries=[
            EntryOutput(
                id=entry.id,
                question=entry.question,
                answer=entry.answer,
                practice=entry.practice,
                created_at=entry.created_at,
                facts=[
                    facts[entry.career_slug, key]
                    for key in entry.fact_keys
                    if (entry.career_slug, key) in facts
                ],
            )
            for entry in entries
        ],
    )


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
    """Withdraws permission and deletes every question and answer."""
    session.execute(delete(AIPermission).where(AIPermission.user_id == user_id))
    session.execute(delete(AdviceEntry).where(AdviceEntry.user_id == user_id))
    session.commit()


def ask(session: Session, user_id: UUID, ai: AI, text: str) -> None:
    if not ai.available:
        raise gateway.UNAVAILABLE
    if _permission(session, user_id) is None:
        raise NOT_AGREED
    roadmap = get_roadmap(session, user_id)
    if roadmap.career is None:
        raise AppError(409, "no_roadmap", "Choose a career with a roadmap before you ask.")
    slug = roadmap.career.slug

    turns: list[Turn] = []
    for entry in reversed(_latest(session, user_id, REMEMBERED)):
        # Practice answers would confuse the AI, and another career has other facts.
        if entry.career_slug == slug and not entry.practice:
            turns += [Turn("user", entry.question), Turn("assistant", entry.answer)]
    about = prompt.about(get_profile(session, user_id), roadmap)
    turns.append(Turn("user", prompt.question(about, text)))

    if not allow(session, ADVICE_QUESTIONS, str(user_id)):
        raise AppError(
            429, "too_many_questions", "You have used all your questions for now. Try tomorrow."
        )
    try:
        advice = gateway.ask(
            session, ai, prompt.instructions(roadmap), turns, _practice_answer(roadmap)
        )
    except AppError as error:
        if error is not gateway.DECLINED:
            give_back(session, ADVICE_QUESTIONS, str(user_id))
        raise

    # The student may have turned this off, or left VIDYORA, while the AI was writing.
    if _permission(session, user_id, lock=True) is None:
        raise NOT_AGREED
    known = [step.key for step in roadmap.steps]
    session.add(
        AdviceEntry(
            user_id=user_id,
            career_slug=slug,
            question=text,
            answer=advice.answer.replace("\x00", ""),
            fact_keys=[key for key in known if key in advice.fact_keys],
            practice=ai.practice,
        )
    )
    session.commit()


def all_entries(session: Session, user_id: UUID) -> Sequence[AdviceEntry]:
    return session.scalars(
        select(AdviceEntry)
        .where(AdviceEntry.user_id == user_id)
        .order_by(AdviceEntry.created_at, AdviceEntry.id)
    ).all()
