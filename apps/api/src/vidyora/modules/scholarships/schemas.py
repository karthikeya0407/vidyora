"""Shapes of the Scholarships page."""

from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from vidyora.modules.profiles.schemas import EducationLevel

# Who a scholarship is for. An empty list means everyone.
Group = Literal[
    "girl", "sc", "st", "obc", "minority", "disability", "family_loss", "forces", "labour"
]
State = Literal["open", "unknown", "closed"]
Link = Annotated[str, StringConstraints(pattern=r"^https://")]


class Facts(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: Annotated[str, StringConstraints(pattern=r"^[a-z0-9-]{1,60}$")]
    title: str
    provider: str
    levels: Annotated[list[EducationLevel], Field(min_length=1)]
    groups: list[Group]
    states: list[str]
    pays: str
    income: str | None
    rules: Annotated[list[str], Field(min_length=1)]
    note: str | None
    closes_on: date | None
    apply_url: Link
    rules_url: Link
    rules_dated: str | None
    checked_on: date


class Scholarship(Facts):
    # True if the website says it is closed without giving the date.
    closed: bool


class ScholarshipOutput(Facts):
    state: State
    saved: bool


class SaveInput(BaseModel):
    saved: bool


class ScholarshipsOutput(BaseModel):
    today: date
    scholarships: list[ScholarshipOutput]
