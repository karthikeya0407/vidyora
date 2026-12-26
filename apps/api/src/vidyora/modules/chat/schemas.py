"""Shapes of the chat page."""

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

from vidyora.modules.careers.schemas import FactOutput

Way = Literal["simple", "detailed", "steps", "examples", "exam", "notes", "check"]
Note = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=2, max_length=200, pattern=r"^[^\x00-\x1f\x7f]*$"
    ),
]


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
    # Exactly what the AI is told about the student, so they can see it before asking.
    about_you: list[AboutLine]
    settings: SettingsOutput
    chats: list[ChatSummary]


class ChatFact(FactOutput):
    career: str


class TurnOutput(BaseModel):
    id: UUID
    question: str
    answer: str
    practice: bool
    finished: bool
    stopped: bool
    helpful: bool | None
    facts: list[ChatFact]


class ChatOutput(BaseModel):
    id: UUID
    title: str
    turns: list[TurnOutput]
