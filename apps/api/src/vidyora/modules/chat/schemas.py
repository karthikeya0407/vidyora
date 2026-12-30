"""Shapes of the chat page."""

from base64 import b64decode
from datetime import datetime
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

from vidyora.modules.careers.schemas import FactOutput
from vidyora.modules.pdfs.schemas import PageNumber

Way = Literal["simple", "detailed", "steps", "examples", "exam", "notes", "check"]
Note = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=2, max_length=200, pattern=r"^[^\x00-\x1f\x7f]*$"
    ),
]


MOST_PAGES = 5
LARGEST_PICTURE = 2 * 1024 * 1024
# The pictures arrive as text, a third longer than they are. The rest is room for the words.
LARGEST_MESSAGE = MOST_PAGES * (LARGEST_PICTURE * 4 // 3 + 100) + 64 * 1024


def _jpeg(text: object) -> bytes:
    """It arrives as text (base64), which is a third longer than the picture itself."""
    if not isinstance(text, str) or len(text) > LARGEST_PICTURE * 4 // 3 + 4:
        raise ValueError("This picture is too large")
    try:
        picture = b64decode(text, validate=True)
    except ValueError:
        picture = b""
    if not picture.startswith(b"\xff\xd8\xff"):
        raise ValueError("This is not a JPEG picture")
    return picture


Jpeg = Annotated[bytes, BeforeValidator(_jpeg)]


def _unique(notes: list[str]) -> list[str]:
    return list(dict.fromkeys(notes))


class SettingsInput(BaseModel):
    share_results: bool
    notes: Annotated[list[Note], Field(max_length=10), AfterValidator(_unique)]


class SettingsOutput(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    way: Way | None
    share_results: bool
    notes: list[str]


class PageInput(BaseModel):
    page: PageNumber
    picture: Jpeg


def _in_order(pages: list[PageInput]) -> list[PageInput]:
    if len({one.page for one in pages}) < len(pages):
        raise ValueError("The same page was added twice")
    return sorted(pages, key=lambda one: one.page)


class PdfPagesInput(BaseModel):
    """Pictures of the pages, drawn by the student's browser. The PDF itself is never sent."""

    pdf_id: UUID
    pages: Annotated[
        list[PageInput], Field(min_length=1, max_length=MOST_PAGES), AfterValidator(_in_order)
    ]


class MessageInput(BaseModel):
    chat_id: UUID | None = None  # empty for a new chat
    way: Way | None = None  # empty if the AI chooses how to explain
    text: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=2,
            max_length=4000,
            pattern=r"^[^\x00-\x08\x0b-\x1f\x7f]*$",
        ),
    ]
    pdf: PdfPagesInput | None = None
    photos: Annotated[list[Jpeg], Field(max_length=MOST_PAGES)] = []

    @model_validator(mode="after")
    def one_kind_of_picture(self) -> Self:
        if self.pdf and self.photos:
            raise ValueError("Send pages or photos, not both")
        return self


class AgainInput(BaseModel):
    turn_id: UUID
    way: Way | None = None


class StopInput(BaseModel):
    answer_id: UUID


class RatingInput(BaseModel):
    helpful: bool | None  # empty takes the rating back


class AboutLine(BaseModel):
    label: str
    value: str


class ChatSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    updated_at: datetime


class ChatHome(BaseModel):
    available: bool
    practice: bool
    company: str
    agreed: bool
    agreed_to_pdf_pages: bool
    agreed_to_photos: bool
    # Exactly what the AI is told about the student, so they can see it before asking.
    about_you: list[AboutLine]
    settings: SettingsOutput
    chats: list[ChatSummary]


class ChatFact(FactOutput):
    career: str


class PagesOutput(BaseModel):
    pdf_id: UUID
    title: str
    pages: list[int]


class TurnOutput(BaseModel):
    id: UUID
    question: str
    answer: str
    practice: bool
    finished: bool
    stopped: bool
    helpful: bool | None
    facts: list[ChatFact]
    pdf: PagesOutput | None
    photos: list[int]  # their numbers, to ask for them one by one


class ChatOutput(BaseModel):
    id: UUID
    title: str
    turns: list[TurnOutput]
