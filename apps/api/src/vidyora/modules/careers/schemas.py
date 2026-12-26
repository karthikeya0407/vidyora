"""Shapes of the career pages."""

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict


class _FromDatabase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class CareerSummary(_FromDatabase):
    slug: str
    title: str
    field: str
    summary: str


class SourceOutput(_FromDatabase):
    publisher: str
    title: str
    url: str
    dated: str | None
    checked_on: date


class FactOutput(_FromDatabase):
    key: str
    country_code: str
    heading: str
    detail: str
    status: Literal["official", "trusted", "ai_suggestion", "unverified"]
    source: SourceOutput | None


class CareerOutput(CareerSummary):
    tasks: list[str]
    not_confirmed: list[str]
    facts: list[FactOutput]
