"""Reads our own writing tasks from tasks.json.

Never change or reuse the id of a published task: students' writing refers to it.
"""

from functools import lru_cache
from pathlib import Path
from typing import Annotated, Self

from pydantic import BaseModel, Field, TypeAdapter, model_validator

from vidyora.modules.practice.questions import Source


class Task(BaseModel):
    id: Annotated[str, Field(max_length=40)]
    title: str
    task: str
    passage: str | None = None
    # The fewest and the most words. Our own advice, because the notices give no number.
    words: tuple[int, int]
    minutes: int
    hints: list[str]
    checks: list[str]


class Kind(BaseModel):
    id: str
    name: str
    about: str
    used_in: str
    sources: list[Source]
    checks: list[str]
    tasks: list[Task]

    @model_validator(mode="after")
    def tasks_get_the_shared_checks(self) -> Self:
        for task in self.tasks:
            task.checks = [*self.checks, *task.checks]
        return self


@lru_cache
def kinds() -> list[Kind]:
    content = (Path(__file__).parent / "tasks.json").read_bytes()
    return TypeAdapter(list[Kind]).validate_json(content)


@lru_cache
def tasks() -> dict[str, tuple[Kind, Task]]:
    return {task.id: (kind, task) for kind in kinds() for task in kind.tasks}
