"""Shapes of the projects and of a student's work on them."""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from vidyora.modules.resumes.schemas import Line, Lines

Key = Annotated[str, StringConstraints(pattern=r"^[a-z0-9-]{1,60}$")]
Texts = Annotated[list[str], Field(min_length=1)]


class Step(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Students' progress refers to this name, so never change it once a project is published.
    key: Key
    title: str
    how: str


class Project(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: Key
    title: Annotated[str, StringConstraints(max_length=60)]
    size: Literal["small", "medium", "large"]
    hours: Annotated[int, Field(ge=1, le=40)]  # our own guess
    summary: str
    careers: Texts
    learn: Texts
    need: Texts
    steps: Annotated[list[Step], Field(min_length=4, max_length=7)]
    checks: Texts
    careful: str | None


class WorkInput(BaseModel):
    steps: Annotated[list[Key], Field(max_length=20)] = []
    result: Lines = ""
    link: Line = ""
    finished: bool = False


class WorkOutput(BaseModel):
    steps: list[str]
    result: str
    link: str
    started_at: datetime
    finished_at: datetime | None


class ListedProject(BaseModel):
    id: str
    title: str
    size: str
    hours: int
    summary: str
    for_goal: bool
    steps: int
    steps_done: int | None  # None until the student starts
    finished_at: datetime | None


class ProjectsOutput(BaseModel):
    goal: str | None
    projects: list[ListedProject]


class ProjectOutput(BaseModel):
    project: Project
    work: WorkOutput | None
    in_resume: bool
