"""Shapes of the exam calendar."""

from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from vidyora.modules.planner.schemas import ExamInput

Subject = Literal[
    "engineering",
    "health",
    "science",
    "design",
    "law",
    "business",
    "university",
    "teaching",
    "government",
    "defence",
]
State = Literal["open", "later", "closed", "waiting", "over"]
Link = Annotated[str, StringConstraints(pattern=r"^https://")]


class Facts(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: Annotated[str, StringConstraints(pattern=r"^[a-z0-9-]{1,60}$")]
    title: Annotated[str, StringConstraints(max_length=100)]  # also the exam's name in the plan
    leads_to: str
    subjects: Annotated[list[Subject], Field(min_length=1)]
    careers: list[str]
    opens_on: date | None
    closes_on: date | None
    late_until: date | None  # the last day with a late fee
    starts_on: date | None
    ends_on: date | None
    days: str | None  # the exam days in words, if they are not one simple stretch
    note: str | None
    website: Link
    source: Link  # where we read the dates
    checked_on: date


class Exam(Facts):
    # True if applications are over but the page gives no last date we could use.
    closed: bool


class AdmissionLink(BaseModel):
    id: str
    title: str


class ExamOutput(Facts):
    state: State
    admissions: list[AdmissionLink]  # who gives seats after this exam, if we have a guide


class CalendarOutput(BaseModel):
    today: date
    goal: str | None
    career: str | None  # the career we know for that goal
    planned: ExamInput | None
    exams: list[ExamOutput]
