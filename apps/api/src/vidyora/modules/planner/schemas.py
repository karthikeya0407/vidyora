"""Shapes of the study plan."""

from datetime import date
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from vidyora.modules.profiles.schemas import Label

First = Literal["goal", "weak", "reading"]


class DoneInput(BaseModel):
    done: bool


class BreakInput(BaseModel):
    """Without days, the break ends."""

    days: Annotated[int, Field(ge=1, le=14)] | None


class OwnTaskInput(BaseModel):
    title: Label
    minutes: Annotated[int, Field(ge=5, le=240)]
    day: date


class FirstInput(BaseModel):
    first: First | None


class ExamInput(BaseModel):
    name: Label
    day: date


class ExamOutput(BaseModel):
    name: str
    day: date
    days_left: int


class TaskOutput(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    detail: str
    link: str
    minutes: int
    moved: bool
    done: bool
    own: bool
    day: date


class DayOutput(BaseModel):
    day: date
    study: bool
    planned: int
    done: int


class PlanOutput(BaseModel):
    today: date
    state: Literal["study", "rest", "break", "exam"]
    tasks: list[TaskOutput]
    # Tasks that already wait on a later day.
    coming: list[TaskOutput]
    lighter: bool
    # Where a moved task goes, or when studying starts again.
    next_day: date
    back_on: date | None
    minutes: int
    # True if the student has not told us their study time, so we chose it.
    time_guessed: bool
    has_roadmap: bool
    first: First | None
    exam: ExamOutput | None
    week: list[DayOutput]
    last_week: int
