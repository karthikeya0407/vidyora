"""How the chat explains, what it remembers, and what else the student lets it use."""

from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from vidyora.modules.assignments.models import Writing
from vidyora.modules.assignments.tasks import tasks
from vidyora.modules.chat.models import ChatSettings
from vidyora.modules.chat.schemas import AboutLine, SettingsOutput
from vidyora.modules.practice.service import get_home as get_practice

MOST_WRITINGS = 5


def read(session: Session, user_id: UUID) -> SettingsOutput:
    found = session.get(ChatSettings, user_id)
    if found is None:
        return SettingsOutput(way=None, share_results=False, notes=[])
    return SettingsOutput.model_validate(found)


def save(session: Session, user_id: UUID, **values: Any) -> None:
    """Changes only the given settings. The caller commits."""
    session.execute(
        insert(ChatSettings)
        .values(user_id=user_id, **values)
        .on_conflict_do_update(index_elements=[ChatSettings.user_id], set_=values)
    )


def about(session: Session, user_id: UUID, settings: SettingsOutput) -> list[AboutLine]:
    """What the AI is told besides the profile. Results are added only if the student agreed."""
    lines = {"Please remember": "; ".join(settings.notes)}
    if settings.share_results:
        subjects = get_practice(session, user_id).subjects
        scores = [
            (one.name, sum(topic.right for topic in one.topics), sum(t.asked for t in one.topics))
            for one in subjects
        ]
        lines |= {
            "Latest practice tests": ", ".join(
                f"{name}: {right} of {asked} right" for name, right, asked in scores if asked
            ),
            "Topics to study again": ", ".join(
                f"{topic.name} ({one.name})"
                for one in subjects
                for topic in one.topics
                if topic.weak
            ),
            "Writing handed in": ", ".join(_writing_titles(session, user_id)),
        }
    return [AboutLine(label=label, value=value) for label, value in lines.items() if value]


def _writing_titles(session: Session, user_id: UUID) -> list[str]:
    """Only the titles of the latest tasks, never what the student wrote."""
    done = session.scalars(
        select(Writing.task)
        .where(Writing.user_id == user_id, Writing.handed_in_at.is_not(None))
        .order_by(Writing.handed_in_at.desc())
    )
    known = tasks()
    return [known[task][1].title for task in dict.fromkeys(done) if task in known][:MOST_WRITINGS]
