"""Reads our exam dates from exams.json.

Every date in that file was read on an official website. Before changing one, read the page again
and set checked_on to that day. A date that is not announced stays empty: never write a guess.
"""

from datetime import date
from functools import lru_cache
from pathlib import Path

from pydantic import TypeAdapter

from vidyora.modules.admissions.service import all_guides
from vidyora.modules.exam_calendar.schemas import AdmissionLink, Exam, ExamOutput, State

FILE = Path(__file__).with_name("exams.json")


@lru_cache
def all_exams() -> list[Exam]:
    return TypeAdapter(list[Exam]).validate_json(FILE.read_bytes())


def state_of(exam: Exam, today: date) -> State:
    """The last day to apply, and the last exam day, still count."""
    last_exam_day = exam.ends_on or exam.starts_on
    if last_exam_day is None:
        return "waiting"
    if last_exam_day < today:
        return "over"
    last_day = exam.late_until or exam.closes_on
    if exam.closed or (last_day and last_day < today):
        return "closed"
    # Without both dates we cannot say that applications are open.
    if exam.opens_on and last_day and exam.opens_on <= today:
        return "open"
    return "later"


def listed(today: date) -> list[ExamOutput]:
    """What needs action first comes first."""
    order: tuple[State, ...] = ("open", "later", "closed", "waiting", "over")
    found = [
        ExamOutput(
            **one.model_dump(exclude={"closed"}),
            state=state_of(one, today),
            admissions=[
                AdmissionLink(id=guide.id, title=guide.title)
                for guide in all_guides()
                if one.id in guide.exams
            ],
        )
        for one in all_exams()
    ]

    def place(one: ExamOutput) -> tuple[int, date, date]:
        by_action = {
            "open": one.late_until or one.closes_on,
            "later": one.opens_on,
        }.get(one.state)
        return (
            order.index(one.state),
            by_action or date.max if one.state in ("open", "later") else date.min,
            one.starts_on or date.max,
        )

    return sorted(found, key=place)
