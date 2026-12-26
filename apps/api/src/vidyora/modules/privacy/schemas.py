"""Shapes of the privacy requests, and of the file people download."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from vidyora.modules.identity.schemas import Name, TypedPassword
from vidyora.modules.profiles.schemas import ProfileOutput
from vidyora.modules.roadmaps.schemas import StepStatus


class NameInput(BaseModel):
    display_name: Name


class DeleteAccountInput(BaseModel):
    password: TypedPassword


class AccountRecord(BaseModel):
    name: str
    email: str
    created_at: datetime
    email_confirmed_at: datetime | None
    confirmed_18_or_over_at: datetime


class StepRecord(BaseModel):
    career: str
    step: str
    status: StepStatus
    changed_at: datetime


class SavedResourceRecord(BaseModel):
    resource: str
    saved_at: datetime


class AIPermissionRecord(BaseModel):
    company: str
    agreed_at: datetime


class ChatTurnRecord(BaseModel):
    asked_at: datetime
    question: str
    answer: str
    practice_answer: bool


class ChatRecord(BaseModel):
    title: str
    started_at: datetime
    questions: list[ChatTurnRecord]


class LoginRecord(BaseModel):
    logged_in_at: datetime
    last_used_at: datetime
    ends_at: datetime


class ActivityRecord(BaseModel):
    action: str
    at: datetime


class ExportOutput(BaseModel):
    about: Literal["Everything VIDYORA stores about you, except your scrambled password."] = (
        "Everything VIDYORA stores about you, except your scrambled password."
    )
    downloaded_at: datetime
    account: AccountRecord
    profile: ProfileOutput
    roadmap_progress: list[StepRecord]
    saved_resources: list[SavedResourceRecord]
    ai_permission: AIPermissionRecord | None
    ai_chats: list[ChatRecord]
    current_logins: list[LoginRecord]
    account_activity: list[ActivityRecord]
