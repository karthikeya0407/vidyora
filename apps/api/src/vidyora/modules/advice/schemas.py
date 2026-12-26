"""Shapes of the advice page."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, Field, StringConstraints

from vidyora.modules.careers.schemas import FactOutput


class QuestionInput(BaseModel):
    question: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=3,
            max_length=500,
            pattern=r"^[^\x00-\x09\x0b-\x1f\x7f]*$",
        ),
    ]


class Advice(BaseModel):
    """What the AI must send back."""

    answer: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)]
    fact_keys: Annotated[list[str], Field(max_length=20)]


class AboutLine(BaseModel):
    label: str
    value: str


class EntryOutput(BaseModel):
    id: UUID
    question: str
    answer: str
    practice: bool
    created_at: datetime
    facts: list[FactOutput]


class AdviceOutput(BaseModel):
    available: bool
    practice: bool
    company: str
    agreed: bool
    questions_a_day: int
    left_today: int
    # Exactly what the AI is told about the student, so they can see it before asking.
    about_you: list[AboutLine]
    entries: list[EntryOutput]
