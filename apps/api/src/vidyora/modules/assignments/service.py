"""Keeps students' drafts, takes in finished writing and adds feedback to it."""

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from sqlalchemy import delete, func, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from vidyora.core.errors import AppError
from vidyora.modules.ai import gateway
from vidyora.modules.ai.gateway import AI, COMPANY, SetAside
from vidyora.modules.ai.shapes import Reply, Turn
from vidyora.modules.ai.stream import Listener
from vidyora.modules.assignments import prompt
from vidyora.modules.assignments.models import Writing
from vidyora.modules.assignments.schemas import (
    AIState,
    AssignmentsHome,
    DraftInput,
    DraftOutput,
    FeedbackOutput,
    KindOutput,
    PastWriting,
    TaskOutput,
    TaskPage,
    TaskSummary,
    WritingOutput,
)
from vidyora.modules.assignments.tasks import Kind, Task, kinds, tasks
from vidyora.modules.chat.service import NOT_AGREED, find_permission
from vidyora.modules.identity.rate_limits import WRITINGS, allow

MOST_SHOWN = 20

NO_TASK = AppError(404, "task_not_found", "We don’t have this task.")
NOT_FOUND = AppError(404, "writing_not_found", "This writing is not in your list.")
EMPTY = AppError(422, "nothing_written", "Write your answer before you hand it in.")
HAS_FEEDBACK = AppError(409, "has_feedback", "This writing already has feedback.")


def get_home(session: Session, user_id: UUID) -> AssignmentsHome:
    writings = all_writings(session, user_id)
    drafts = {one.task for one in writings if one.handed_in_at is None}
    done = Counter(one.task for one in writings if one.handed_in_at)
    return AssignmentsHome(
        kinds=[
            KindOutput(
                **kind.model_dump(exclude={"tasks", "checks"}),
                tasks=[
                    TaskSummary(
                        **task.model_dump(include={"id", "title", "words", "minutes"}),
                        has_draft=task.id in drafts,
                        times_handed_in=done[task.id],
                    )
                    for task in kind.tasks
                ],
            )
            for kind in kinds()
        ],
        past=_past(writings),
    )


def get_task(session: Session, user_id: UUID, task_id: str) -> TaskPage:
    kind, task = _task(task_id)
    writings = [one for one in all_writings(session, user_id) if one.task == task_id]
    draft = next((one for one in writings if one.handed_in_at is None), None)
    return TaskPage(
        task=_shown(kind, task),
        draft=DraftOutput(id=draft.id, text=draft.text, checks=draft.checks)
        if draft
        else DraftOutput(id=None, text="", checks=[]),
        past=_past(writings),
    )


def save_draft(session: Session, user_id: UUID, task_id: str, data: DraftInput) -> None:
    _save(session, user_id, task_id, data)
    session.commit()


def hand_in(session: Session, user_id: UUID, task_id: str, data: DraftInput) -> UUID:
    if not data.text.strip():
        raise EMPTY
    if not allow(session, WRITINGS, str(user_id)):
        raise AppError(429, "too_many_writings", "You’ve handed in 40 today. Try again tomorrow.")
    _save(session, user_id, task_id, data)
    writing = session.scalars(
        select(Writing)
        .where(Writing.user_id == user_id, Writing.task == task_id, Writing.handed_in_at.is_(None))
        .with_for_update()
    ).one()
    writing.handed_in_at = func.now()
    session.commit()
    return writing.id


def get_writing(session: Session, user_id: UUID, writing_id: UUID, ai: AI) -> WritingOutput:
    writing = _find(session, user_id, writing_id)
    if writing.handed_in_at is None:
        raise NOT_FOUND
    has_draft = session.scalar(
        select(Writing.id).where(
            Writing.user_id == user_id,
            Writing.task == writing.task,
            Writing.handed_in_at.is_(None),
        )
    )
    return WritingOutput(
        id=writing.id,
        task=_shown(*_task(writing.task)),
        text=writing.text,
        words=_words(writing),
        checks=writing.checks,
        handed_in_at=writing.handed_in_at,
        feedback=None
        if writing.feedback is None
        else FeedbackOutput(
            text=writing.feedback,
            practice=bool(writing.feedback_practice),
            finished=bool(writing.feedback_finished),
        ),
        has_draft=has_draft is not None,
        ai=AIState(
            available=ai.available,
            practice=ai.practice,
            agreed=find_permission(session, user_id) is not None,
            company=COMPANY,
        ),
    )


def delete_writing(session: Session, user_id: UUID, writing_id: UUID) -> None:
    session.delete(_find(session, user_id, writing_id))
    session.commit()


@dataclass(frozen=True)
class Prepared:
    """Everything needed to write the feedback after the web request has been checked."""

    writing_id: UUID
    instructions: str
    turns: list[Turn]
    budget: SetAside | None


def prepare_feedback(session: Session, user_id: UUID, writing_id: UUID, ai: AI) -> Prepared:
    """Checks everything that could stop the feedback, so problems appear before it starts."""
    writing = _find(session, user_id, writing_id)
    if writing.handed_in_at is None:
        raise NOT_FOUND
    if not ai.available:
        raise gateway.UNAVAILABLE
    if find_permission(session, user_id) is None:
        raise NOT_AGREED
    if not _may_replace(writing, ai):
        raise HAS_FEEDBACK
    instructions = prompt.instructions(*_task(writing.task))
    turns = prompt.turns(writing.text)
    budget = gateway.set_aside(session, ai, instructions, turns)
    return Prepared(writing_id, instructions, turns, budget)


def write_feedback(
    session: Session, user_id: UUID, ai: AI, job: Prepared, listener: Listener
) -> dict[str, Any]:
    feedback, finished = "", True
    for part in gateway.write(
        session, ai, job.budget, job.instructions, job.turns, prompt.PRACTICE_FEEDBACK
    ):
        if isinstance(part, Reply):
            finished = part.ending == "finished"
        elif shown := part.replace("\x00", ""):
            feedback += shown
            listener.say(shown)
    if not feedback.strip():
        raise gateway.NO_ANSWER

    # The student may have turned the AI off or deleted the writing meanwhile.
    if find_permission(session, user_id, lock=True) is None:
        raise NOT_AGREED
    writing = _find(session, user_id, job.writing_id, lock=True)
    if _may_replace(writing, ai):  # another window may have been faster
        writing.feedback = feedback.strip()
        writing.feedback_practice = ai.practice
        writing.feedback_finished = finished
    session.commit()
    return {}


def all_writings(session: Session, user_id: UUID) -> Sequence[Writing]:
    """The newest comes first."""
    return session.scalars(
        select(Writing)
        .where(Writing.user_id == user_id)
        .order_by(Writing.changed_at.desc(), Writing.id.desc())
    ).all()


def title_of(writing: Writing) -> str:
    return _task(writing.task)[1].title


def _may_replace(writing: Writing, ai: AI) -> bool:
    """Real feedback stays. A sample makes room for it once the real AI is connected."""
    return writing.feedback is None or (bool(writing.feedback_practice) and not ai.practice)


def _save(session: Session, user_id: UUID, task_id: str, data: DraftInput) -> None:
    """There is one draft for each task. An empty one is not kept."""
    _, task = _task(task_id)
    checks = [check for check in task.checks if check in data.checks]
    if not data.text.strip() and not checks:
        session.execute(
            delete(Writing).where(
                Writing.user_id == user_id,
                Writing.task == task_id,
                Writing.handed_in_at.is_(None),
            )
        )
        return
    session.execute(
        insert(Writing)
        .values(user_id=user_id, task=task_id, text=data.text, checks=checks)
        .on_conflict_do_update(
            index_elements=[Writing.user_id, Writing.task],
            index_where=text("handed_in_at IS NULL"),
            set_={"text": data.text, "checks": checks, "changed_at": func.now()},
        )
    )


def _task(task_id: str) -> tuple[Kind, Task]:
    found = tasks().get(task_id)
    if found is None:
        raise NO_TASK
    return found


def _shown(kind: Kind, task: Task) -> TaskOutput:
    return TaskOutput(kind=kind.name, **task.model_dump())


def _words(writing: Writing) -> int:
    return len(writing.text.split())


def _past(writings: Sequence[Writing]) -> list[PastWriting]:
    return [
        PastWriting(
            id=one.id,
            title=title_of(one),
            handed_in_at=one.handed_in_at,
            words=_words(one),
            has_feedback=one.feedback is not None,
        )
        for one in writings
        if one.handed_in_at
    ][:MOST_SHOWN]


def _find(session: Session, user_id: UUID, writing_id: UUID, lock: bool = False) -> Writing:
    query = select(Writing).where(Writing.id == writing_id, Writing.user_id == user_id)
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    writing = session.scalar(query)
    if writing is None:
        raise NOT_FOUND
    return writing
