"""Shapes of the roadmap."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from vidyora.modules.careers.schemas import CareerSummary, FactOutput

StepStatus = Literal["done", "not_for_me"]


class StepInput(BaseModel):
    status: StepStatus | None


class StepOutput(FactOutput):
    progress: StepStatus | None
    changed_at: datetime | None


class RoadmapOutput(BaseModel):
    """Without a goal, or for a goal we have no checked steps for, there is no career."""

    goal: str | None
    career: CareerSummary | None = None
    steps: list[StepOutput] = []
    next_key: str | None = None
    not_confirmed: list[str] = []
