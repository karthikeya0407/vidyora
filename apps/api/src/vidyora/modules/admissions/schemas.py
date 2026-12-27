"""Shapes of the college admission guides."""

from datetime import date
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Link = Annotated[str, StringConstraints(pattern=r"^https://")]
Texts = Annotated[list[str], Field(min_length=1)]


class Part(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Choice(Part):
    """What a student can do with a seat, in the words the official website uses."""

    name: str
    meaning: str


class Amount(Part):
    who: str
    rupees: Annotated[int, Field(ge=0)]


class Fee(Part):
    what: str
    amounts: Annotated[list[Amount], Field(min_length=1)]
    back: str  # what happens to the money later, or empty


class PastDate(Part):
    what: str
    starts_on: date
    ends_on: date | None


class Source(Part):
    title: str
    url: Link


class Guide(Part):
    id: Annotated[str, StringConstraints(pattern=r"^[a-z0-9-]{1,60}$")]
    title: str
    run_by: str
    full_name: str
    gives: str
    based_on: str
    exams: list[str]  # ids in the exam calendar
    careers: list[str]
    steps: Texts
    choices: Annotated[list[Choice], Field(min_length=1)]
    fees: Annotated[list[Fee], Field(min_length=1)]
    lose: Texts
    documents: Texts
    year: int  # the admission year the dates and fees belong to
    dates: list[PastDate]
    note: str | None
    unknown: list[str]
    website: Link
    sources: Annotated[list[Source], Field(min_length=1)]
    checked_on: date


class AdmissionsOutput(BaseModel):
    goal: str | None
    career: str | None  # the career we know for that goal
    guides: list[Guide]
