"""Reads our scholarships from scholarships.json.

Every fact in that file was read on an official website. Before changing one, read the page again
and set checked_on to that day.
"""

from collections.abc import Sequence
from datetime import date
from functools import lru_cache
from pathlib import Path
from uuid import UUID

from pydantic import TypeAdapter
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from vidyora.core.errors import AppError
from vidyora.modules.scholarships.models import SavedScholarship
from vidyora.modules.scholarships.schemas import Scholarship, ScholarshipOutput, State

FILE = Path(__file__).with_name("scholarships.json")


@lru_cache
def all_scholarships() -> list[Scholarship]:
    return TypeAdapter(list[Scholarship]).validate_json(FILE.read_bytes())


def state_of(scholarship: Scholarship, today: date) -> State:
    """The last date itself is still open. Without a date we don't guess."""
    last_day = scholarship.closes_on
    if scholarship.closed or (last_day and last_day < today):
        return "closed"
    return "open" if last_day else "unknown"


def listed(today: date, saved: frozenset[str] = frozenset()) -> list[ScholarshipOutput]:
    """Those that close soonest come first, and closed ones last."""
    order: tuple[State, ...] = ("open", "unknown", "closed")
    found = [
        ScholarshipOutput(
            **one.model_dump(exclude={"closed"}),
            state=state_of(one, today),
            saved=one.id in saved,
        )
        for one in all_scholarships()
    ]
    return sorted(found, key=lambda one: (order.index(one.state), one.closes_on or date.max))


def save(session: Session, user_id: UUID, scholarship_id: str, saved: bool) -> None:
    if all(one.id != scholarship_id for one in all_scholarships()):
        raise AppError(404, "scholarship_not_found", "This scholarship is no longer in our list.")
    row = {"user_id": user_id, "scholarship_id": scholarship_id}
    if saved:
        session.execute(insert(SavedScholarship).values(**row).on_conflict_do_nothing())
    else:
        session.execute(delete(SavedScholarship).filter_by(**row))
    session.commit()


def all_saved(session: Session, user_id: UUID) -> Sequence[SavedScholarship]:
    return session.scalars(
        select(SavedScholarship)
        .where(SavedScholarship.user_id == user_id)
        .order_by(SavedScholarship.saved_at, SavedScholarship.scholarship_id)
    ).all()
