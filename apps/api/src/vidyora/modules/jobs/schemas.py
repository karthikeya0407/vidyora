"""Shapes of the job pages."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Education = Literal[2, 3, 4, 5]


class JobSearch(BaseModel):
    q: Annotated[str, StringConstraints(max_length=100, pattern=r"^[^\x00]*$")] = ""
    field: Annotated[str, StringConstraints(max_length=60, pattern=r"^[^\x00]*$")] = ""
    education: Annotated[int | None, Field(ge=2, le=5)] = None
    page: Annotated[int, Field(ge=1, le=1000)] = 1


class _FromDatabase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class JobSummary(_FromDatabase):
    slug: str
    title: str
    field: str
    education: Education | None
    known_as: str | None = None  # another name for the job, when that is what was searched for


class JobOutput(JobSummary):
    code: str
    summary: str
    tasks: list[str]


class FieldOutput(BaseModel):
    name: str
    jobs: int


class JobResults(BaseModel):
    total: int
    pages: int
    jobs: list[JobSummary]
    fields: list[FieldOutput]  # every field, with how many jobs it has in all
    corrected: str | None = None  # the search used instead, after fixing a typing mistake
    elsewhere: int = 0  # with nothing found, how many jobs other fields and levels have
