"""Shapes of the PDF reader."""

from datetime import datetime
from typing import Annotated, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

PageNumber = Annotated[int, Field(ge=1, le=100_000)]
NoteText = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=5000, pattern=r"^[^\x00]*$"),
]


class PlaceInput(BaseModel):
    """Where the student is. Only their browser knows how many pages there are."""

    page: PageNumber
    pages: PageNumber

    @model_validator(mode="after")
    def page_must_exist(self) -> Self:
        if self.page > self.pages:
            raise ValueError("There is no such page")
        return self


class NoteInput(BaseModel):
    page: PageNumber
    text: NoteText


class NoteChange(BaseModel):
    text: NoteText


class NoteOutput(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    page: int
    text: str


class PdfSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    size: int
    page: int
    pages: int | None
    added_at: datetime


class PdfOutput(PdfSummary):
    notes: list[NoteOutput]


class Shelf(BaseModel):
    pdfs: list[PdfSummary]
    used: int
    space: int
    largest_file: int
