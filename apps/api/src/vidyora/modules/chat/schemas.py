"""Shapes of the chat page."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, StringConstraints

from vidyora.modules.careers.schemas import FactOutput


class MessageInput(BaseModel):
    chat_id: UUID | None = None  # empty for a new chat
    text: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=2,
            max_length=4000,
            pattern=r"^[^\x00-\x08\x0b-\x1f\x7f]*$",
        ),
    ]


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
    messages_a_day: int
    left_today: int
    # Exactly what the AI is told about the student, so they can see it before asking.
    about_you: list[AboutLine]
    chats: list[ChatSummary]


class ChatFact(FactOutput):
    career: str


class TurnOutput(BaseModel):
    id: UUID
    question: str
    answer: str
    practice: bool
    finished: bool
    facts: list[ChatFact]


class ChatOutput(BaseModel):
    id: UUID
    title: str
    turns: list[TurnOutput]
