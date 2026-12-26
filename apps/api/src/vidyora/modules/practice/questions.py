"""Reads our own questions from questions.json.

Never change or reuse the id of a published question, and never reorder its options: finished
tests refer to both. To retire a question, mark it "retired" instead of deleting it.
"""

from functools import lru_cache
from pathlib import Path
from typing import Annotated, Self

from pydantic import BaseModel, Field, TypeAdapter, model_validator


class Source(BaseModel):
    name: str
    url: Annotated[str, Field(pattern=r"^https://")]


class Question(BaseModel):
    id: str
    topic: str
    question: str
    options: Annotated[list[str], Field(min_length=4, max_length=4)]
    answer: Annotated[int, Field(ge=0, le=3)]
    why: str
    passage: str | None = None
    # Where a fact was checked. Every general awareness question has one.
    source: Source | None = None
    retired: bool = False

    @model_validator(mode="after")
    def options_must_differ(self) -> Self:
        if len(set(self.options)) != len(self.options):
            raise ValueError(f"{self.id} has the same option twice")
        return self


class Subject(BaseModel):
    id: str
    name: str
    about: str
    questions: list[Question]


@lru_cache
def subjects() -> dict[str, Subject]:
    content = (Path(__file__).parent / "questions.json").read_bytes()
    return {one.id: one for one in TypeAdapter(list[Subject]).validate_json(content)}


@lru_cache
def questions() -> dict[str, Question]:
    return {one.id: one for subject in subjects().values() for one in subject.questions}


@lru_cache
def subject_of() -> dict[str, str]:
    return {one.id: subject.id for subject in subjects().values() for one in subject.questions}
