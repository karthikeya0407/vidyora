"""Reads our scholarships from scholarships.json.

Every fact in that file was read on an official website. Before changing one, read the page again
and set checked_on to that day.
"""

from datetime import date
from functools import lru_cache
from pathlib import Path

from pydantic import TypeAdapter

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


def listed(today: date) -> list[ScholarshipOutput]:
    """Those that close soonest come first, and closed ones last."""
    order: tuple[State, ...] = ("open", "unknown", "closed")
    found = [
        ScholarshipOutput(**one.model_dump(exclude={"closed"}), state=state_of(one, today))
        for one in all_scholarships()
    ]
    return sorted(found, key=lambda one: (order.index(one.state), one.closes_on or date.max))
