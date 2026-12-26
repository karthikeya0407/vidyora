"""Shapes of the study plan."""

from datetime import date
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DoneInput(BaseModel):
    done: bool


class BreakInput(BaseModel):
    """Without days, the break ends."""

    days: Annotated[int, Field(ge=1, le=14)] | None


class TaskOutput(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    detail: str
    link: str
    minutes: int
    moved: bool
    done: bool


class DayOutput(BaseModel):
    day: date
    study: bool
    planned: int
    done: int


class PlanOutput(BaseModel):
    today: date
    state: Literal["study", "rest", "break"]
    tasks: list[TaskOutput]
    lighter: bool
    # Where a moved task goes, or when studying starts again.
    next_day: date
    back_on: date | None
    minutes: int
    # True if the student has not told us their study time, so we chose it.
    time_guessed: bool
    has_roadmap: bool
    week: list[DayOutput]
    last_week: int
