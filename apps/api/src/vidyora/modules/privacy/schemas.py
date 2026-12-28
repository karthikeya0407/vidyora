"""Shapes of the privacy requests, and of the file people download."""

from datetime import date, datetime

from pydantic import BaseModel

from vidyora.modules.identity.schemas import Name, TypedPassword
from vidyora.modules.profiles.schemas import ProfileOutput
from vidyora.modules.resumes.schemas import Resume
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


class SavedScholarshipRecord(BaseModel):
    scholarship: str
    saved_at: datetime


class PdfNoteRecord(BaseModel):
    page: int
    text: str
    written_at: datetime
    changed_at: datetime


class PdfRecord(BaseModel):
    title: str
    size_in_bytes: int
    added_at: datetime
    last_opened_at: datetime
    page: int
    pages: int | None
    notes: list[PdfNoteRecord]


class AIPermissionRecord(BaseModel):
    company: str
    agreed_at: datetime
    pdf_pages_agreed_at: datetime | None
    photos_agreed_at: datetime | None


class ChatSettingsRecord(BaseModel):
    way_of_explaining: str | None
    uses_practice_results: bool
    asked_to_remember: list[str]


class ChatTurnRecord(BaseModel):
    asked_at: datetime
    question: str
    pdf_shown: str | None
    pdf_pages_shown: list[int]
    photos_shown: int
    answer: str
    practice_answer: bool
    stopped: bool
    found_helpful: bool | None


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


class PracticeAnswerRecord(BaseModel):
    question: str
    your_answer: str | None
    correct_answer: str | None


class PracticeTestRecord(BaseModel):
    subject: str
    started_at: datetime
    finished_at: datetime | None
    right: int | None
    marks: float | None
    out_of: int | None
    answers: list[PracticeAnswerRecord]


class WritingRecord(BaseModel):
    task: str
    text: str
    ticked: list[str]
    started_at: datetime
    handed_in_at: datetime | None
    feedback: str | None
    sample_feedback: bool | None


class ProjectRecord(BaseModel):
    project: str
    steps_done: list[str]
    result: str
    link: str
    started_at: datetime
    last_changed_at: datetime
    finished_at: datetime | None


class PlanTaskRecord(BaseModel):
    day: date
    task: str
    about: str
    minutes: int
    finished_at: datetime | None


class PlanDayRecord(BaseModel):
    day: date
    study_minutes: int
    career: str | None
    made_lighter: bool


class PlanRecord(BaseModel):
    days: list[PlanDayRecord]
    tasks: list[PlanTaskRecord]
    last_break_ends_on: date | None
    comes_first: str | None
    exam_name: str | None
    exam_day: date | None


class ExportOutput(BaseModel):
    about: str = (
        "Everything VIDYORA stores about you, except your scrambled password and your PDF files. "
        "You can download those from Your PDFs, on the Learn page."
    )
    downloaded_at: datetime
    account: AccountRecord
    profile: ProfileOutput
    roadmap_progress: list[StepRecord]
    saved_resources: list[SavedResourceRecord]
    saved_scholarships: list[SavedScholarshipRecord]
    pdfs: list[PdfRecord]
    practice_tests: list[PracticeTestRecord]
    assignments: list[WritingRecord]
    study_plan: PlanRecord
    projects: list[ProjectRecord]
    resume: Resume | None
    ai_permission: AIPermissionRecord | None
    ai_chat_settings: ChatSettingsRecord
    ai_chats: list[ChatRecord]
    current_logins: list[LoginRecord]
    account_activity: list[ActivityRecord]
