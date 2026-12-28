"""Shapes of the Learn page."""

from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints

Kind = Literal["textbook", "course", "practice", "syllabus", "lab", "guide", "video"]
Slug = Annotated[str, StringConstraints(pattern=r"^[a-z0-9-]{1,60}$")]


class Wanted(BaseModel):
    """What to show. Without any of these, that is everything."""

    q: Annotated[str, StringConstraints(max_length=100, pattern=r"^[^\x00]*$")] = ""
    kind: Kind | None = None
    career: Slug | None = None
    saved: bool = False


class ResourceOutput(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    publisher: str
    url: str
    kind: Kind
    about: str
    subjects: list[str]
    note: str | None
    checked_on: date
    steps: list[str]
    saved: bool = False


class SaveInput(BaseModel):
    saved: bool
