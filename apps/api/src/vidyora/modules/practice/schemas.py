"""Shapes of the practice tests."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, Field

from vidyora.modules.practice.exams import Exam
from vidyora.modules.practice.questions import Source


class StartInput(BaseModel):
    """The subject can also be an exam."""

    subject: Annotated[str, Field(max_length=20)]
    timed: bool = True
    # A third more time, which is what the real exams give to candidates who qualify for it.
    extra_time: bool = False


class AnswerInput(BaseModel):
    question: Annotated[str, Field(max_length=60)]
    choice: Annotated[int, Field(ge=0, le=3)] | None


class NextInput(BaseModel):
    part: Annotated[int, Field(ge=0, le=20)]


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
    marks: float | None
    out_of: int | None


class PracticeHome(BaseModel):
    questions: int
    minutes: int
    subjects: list[SubjectOutput]
    open: OpenTest | None
    past: list[PastTest]
    exams: list[Exam]


class QuestionOutput(BaseModel):
    id: str
    part: int
    passage: str | None
    topic: str
    question: str
    options: list[str]
    chosen: int | None
    # These stay empty until the test is finished.
    answer: int | None
    why: str | None
    source: Source | None


class PartOutput(BaseModel):
    name: str
    questions: int
    out_of: int
    # These stay empty until the test is finished.
    right: int | None
    wrong: int | None
    marks: float | None


class TestOutput(BaseModel):
    id: UUID
    subject: str
    finished: bool
    seconds_left: int | None
    right: int | None
    # Empty for a short test. The questions of other parts are left out until the end.
    parts: list[PartOutput]
    part: int
    marks: float | None
    out_of: int | None
    questions: list[QuestionOutput]
