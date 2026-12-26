"""Shapes of the practice tests."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, Field


class StartInput(BaseModel):
    subject: Annotated[str, Field(max_length=20)]
    timed: bool = True


class AnswerInput(BaseModel):
    question: Annotated[str, Field(max_length=60)]
    choice: Annotated[int, Field(ge=0, le=3)] | None


class StartedOutput(BaseModel):
    id: UUID


class TopicOutput(BaseModel):
    name: str
    right: int
    asked: int
    weak: bool


class SubjectOutput(BaseModel):
    id: str
    name: str
    about: str
    topics: list[TopicOutput]


class OpenTest(BaseModel):
    id: UUID
    subject: str


class PastTest(BaseModel):
    id: UUID
    subject: str
    finished_at: datetime
    right: int
    total: int


class PracticeHome(BaseModel):
    questions: int
    minutes: int
    subjects: list[SubjectOutput]
    open: OpenTest | None
    past: list[PastTest]


class QuestionOutput(BaseModel):
    id: str
    topic: str
    question: str
    options: list[str]
    chosen: int | None
    # Both stay empty until the test is finished.
    answer: int | None
    why: str | None


class TestOutput(BaseModel):
    id: UUID
    subject: str
    finished: bool
    seconds_left: int | None
    right: int | None
    questions: list[QuestionOutput]
