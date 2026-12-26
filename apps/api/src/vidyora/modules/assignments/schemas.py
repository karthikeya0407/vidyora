"""Shapes of the assignment pages."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, Field, StringConstraints

from vidyora.modules.practice.questions import Source

Written = Annotated[
    str,
    StringConstraints(max_length=8000, pattern=r"^[^\x00-\x08\x0b\x0c\x0e-\x1f\x7f]*$"),
]


class DraftInput(BaseModel):
    text: Written
    checks: Annotated[list[Annotated[str, Field(max_length=300)]], Field(max_length=20)]


class HandedInOutput(BaseModel):
    id: UUID


class TaskSummary(BaseModel):
    id: str
    title: str
    words: tuple[int, int]
    minutes: int
    has_draft: bool
    times_handed_in: int


class KindOutput(BaseModel):
    id: str
    name: str
    about: str
    used_in: str
    sources: list[Source]
    tasks: list[TaskSummary]


class PastWriting(BaseModel):
    id: UUID
    title: str
    handed_in_at: datetime
    words: int
    has_feedback: bool


class AssignmentsHome(BaseModel):
    kinds: list[KindOutput]
    past: list[PastWriting]


class TaskOutput(BaseModel):
    id: str
    kind: str
    title: str
    task: str
    passage: str | None
    words: tuple[int, int]
    minutes: int
    hints: list[str]
    checks: list[str]


class DraftOutput(BaseModel):
    id: UUID | None  # empty until something is saved
    text: str
    checks: list[str]


class TaskPage(BaseModel):
    task: TaskOutput
    draft: DraftOutput
    past: list[PastWriting]


class AIState(BaseModel):
    available: bool
    practice: bool
    agreed: bool
    company: str


class FeedbackOutput(BaseModel):
    text: str
    practice: bool
    finished: bool


class WritingOutput(BaseModel):
    id: UUID
    task: TaskOutput
    text: str
    words: int
    checks: list[str]
    handed_in_at: datetime
    feedback: FeedbackOutput | None
    has_draft: bool
    ai: AIState
