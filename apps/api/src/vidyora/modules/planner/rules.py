"""Decides what fits into one day. No database here, so every rule is easy to test."""

from collections.abc import Collection, Sequence
from dataclasses import dataclass, replace
from datetime import date, timedelta
from math import ceil
from uuid import UUID

SHORTEST, LONGEST = 15, 45  # minutes for one study task
MOST_STUDY_TASKS = 4


@dataclass(frozen=True)
class Idea:
    """Something a student could do. For study, the minutes are the most it may take."""

    ref: str
    title: str
    detail: str
    link: str
    minutes: int = SHORTEST
    pdf_id: UUID | None = None


def choose(
    minutes: int,
    practice: Sequence[Idea],
    study: Sequence[Idea],
    exam: Idea | None = None,
    practised_last_time: bool = False,
) -> list[Idea]:
    """Never more than the time there is. At most half goes to practice if there is study to do."""
    chosen = [exam] if exam and exam.minutes <= minutes else []
    left = minutes - sum(idea.minutes for idea in chosen)
    share = left
    if study:
        # A very short day has room for one task only, so practice and study take turns.
        share = left // 2 if left >= 2 * SHORTEST else 0 if practised_last_time else left
    for idea in practice:
        if idea.minutes <= share:
            chosen.append(idea)
            share -= idea.minutes
            left -= idea.minutes
    for place, idea in enumerate(study[:MOST_STUDY_TASKS]):
        # Shared out again each time, because a short task leaves more for the others.
        still = min(len(study), MOST_STUDY_TASKS) - place
        count = min(still, ceil(left / LONGEST), left // SHORTEST)
        if count < 1:
            break
        length = min(LONGEST, left // count // 5 * 5, idea.minutes)
        chosen.append(replace(idea, minutes=length))
        left -= length
    return chosen


def is_too_much(planned: Sequence[int], done: Sequence[int]) -> bool:
    """True if a student finished less than half of their last three planned days."""
    return len(planned) == 3 and 2 * sum(done) < sum(planned)


def lighten(minutes: int) -> int:
    return max(SHORTEST, minutes * 2 // 3 // 5 * 5)


def next_study_day(after: date, study_days: Collection[int]) -> date:
    day = after + timedelta(days=1)
    while day.isoweekday() not in study_days:
        day += timedelta(days=1)
    return day
