"""Collects or removes everything we hold about one person."""

from datetime import UTC, datetime

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from vidyora.core.errors import AppError
from vidyora.core.mail import Mail
from vidyora.modules.assignments.service import all_writings, title_of
from vidyora.modules.chat import settings
from vidyora.modules.chat.models import AIPermission
from vidyora.modules.chat.service import all_chats
from vidyora.modules.identity import emails
from vidyora.modules.identity.models import AuditEvent, LoginSession, User
from vidyora.modules.identity.passwords import verify_password
from vidyora.modules.identity.rate_limits import PASSWORD_TRIES, allow, clear
from vidyora.modules.identity.service import TOO_MANY_TRIES
from vidyora.modules.library.service import all_saved
from vidyora.modules.pdfs.service import all_pdfs
from vidyora.modules.planner.models import PlanBreak
from vidyora.modules.planner.service import all_days, all_settings, all_tasks
from vidyora.modules.practice.service import records
from vidyora.modules.privacy.schemas import (
    AccountRecord,
    ActivityRecord,
    AIPermissionRecord,
    ChatRecord,
    ChatSettingsRecord,
    ChatTurnRecord,
    ExportOutput,
    LoginRecord,
    PdfNoteRecord,
    PdfRecord,
    PlanDayRecord,
    PlanRecord,
    PlanTaskRecord,
    PracticeTestRecord,
    ProjectRecord,
    SavedResourceRecord,
    SavedScholarshipRecord,
    StepRecord,
    WritingRecord,
)
from vidyora.modules.profiles.service import get_profile
from vidyora.modules.projects.service import all_projects, all_works
from vidyora.modules.resumes.service import read as read_resume
from vidyora.modules.roadmaps.service import all_progress
from vidyora.modules.scholarships.service import all_saved as all_saved_scholarships


def rename(session: Session, user: User, display_name: str) -> None:
    user.display_name = display_name
    session.commit()


def export(session: Session, user: User) -> ExportOutput:
    """When a new table stores something about a person, add it here. A test checks this."""
    logins = session.scalars(
        select(LoginSession)
        .where(LoginSession.user_id == user.id)
        .order_by(LoginSession.created_at)
    )
    activity = session.scalars(
        select(AuditEvent).where(AuditEvent.user_id == user.id).order_by(AuditEvent.id)
    )
    permission = session.get(AIPermission, user.id)
    study = all_settings(session, user.id)
    rest = session.get(PlanBreak, user.id)
    chosen = settings.read(session, user.id)
    written = read_resume(session, user)
    known = all_projects()
    return ExportOutput(
        downloaded_at=datetime.now(UTC),
        account=AccountRecord(
            name=user.display_name,
            email=user.email,
            created_at=user.created_at,
            email_confirmed_at=user.email_verified_at,
            confirmed_18_or_over_at=user.adult_confirmed_at,
        ),
        profile=get_profile(session, user.id),
        roadmap_progress=[
            StepRecord.model_validate(
                {
                    "career": row.career_slug,
                    "step": row.step_key,
                    "status": row.status,
                    "changed_at": row.changed_at,
                }
            )
            for row in all_progress(session, user.id)
        ],
        saved_resources=[
            SavedResourceRecord(resource=row.resource_id, saved_at=row.saved_at)
            for row in all_saved(session, user.id)
        ],
        saved_scholarships=[
            SavedScholarshipRecord(scholarship=row.scholarship_id, saved_at=row.saved_at)
            for row in all_saved_scholarships(session, user.id)
        ],
        pdfs=[
            PdfRecord(
                title=pdf.title,
                size_in_bytes=pdf.size,
                added_at=pdf.added_at,
                last_opened_at=pdf.opened_at,
                page=pdf.page,
                pages=pdf.pages,
                notes=[
                    PdfNoteRecord(
                        page=note.page,
                        text=note.text,
                        written_at=note.created_at,
                        changed_at=note.updated_at,
                    )
                    for note in pdf.notes
                ],
            )
            for pdf in all_pdfs(session, user.id)
        ],
        practice_tests=[
            PracticeTestRecord.model_validate(record) for record in records(session, user.id)
        ],
        assignments=[
            WritingRecord(
                task=title_of(one),
                text=one.text,
                ticked=one.checks,
                started_at=one.started_at,
                handed_in_at=one.handed_in_at,
                feedback=one.feedback,
                sample_feedback=one.feedback_practice,
            )
            for one in all_writings(session, user.id)
        ],
        study_plan=PlanRecord(
            days=[
                PlanDayRecord(
                    day=plan.day,
                    study_minutes=plan.minutes,
                    career=plan.career,
                    made_lighter=plan.lighter,
                )
                for plan in all_days(session, user.id)
            ],
            tasks=[
                PlanTaskRecord(
                    day=task.day,
                    task=task.title,
                    about=task.detail,
                    minutes=task.minutes,
                    finished_at=task.done_at,
                )
                for task in all_tasks(session, user.id)
            ],
            last_break_ends_on=rest.back_on if rest else None,
            comes_first=study.first if study else None,
            exam_name=study.exam_name if study else None,
            exam_day=study.exam_day if study else None,
        ),
        projects=[
            ProjectRecord(
                project=known[work.project_id].title
                if work.project_id in known
                else work.project_id,
                steps_done=work.steps,
                result=work.result,
                link=work.link,
                started_at=work.started_at,
                last_changed_at=work.changed_at,
                finished_at=work.finished_at,
            )
            for work in all_works(session, user.id)
        ],
        resume=written.resume if written.saved else None,
        ai_permission=AIPermissionRecord(
            company=permission.company,
            agreed_at=permission.agreed_at,
            pdf_pages_agreed_at=permission.pdf_pages_agreed_at,
            photos_agreed_at=permission.photos_agreed_at,
        )
        if permission
        else None,
        ai_chat_settings=ChatSettingsRecord(
            way_of_explaining=chosen.way,
            uses_practice_results=chosen.share_results,
            asked_to_remember=chosen.notes,
        ),
        ai_chats=[
            ChatRecord(
                title=chat.title,
                started_at=chat.created_at,
                questions=[
                    ChatTurnRecord(
                        asked_at=turn.created_at,
                        question=turn.question,
                        pdf_shown=next((one.pdf.title for one in turn.pages if one.pdf), None),
                        pdf_pages_shown=[one.page for one in turn.pages if one.pdf],
                        photos_shown=sum(one.pdf is None for one in turn.pages),
                        answer=turn.answer,
                        practice_answer=turn.practice,
                        stopped=turn.stopped,
                        found_helpful=turn.helpful,
                    )
                    for turn in chat.turns
                ],
            )
            for chat in all_chats(session, user.id)
        ],
        current_logins=[
            LoginRecord(
                logged_in_at=login.created_at,
                last_used_at=login.last_seen_at,
                ends_at=login.expires_at,
            )
            for login in logins
        ],
        account_activity=[
            ActivityRecord(action=event.action, at=event.created_at) for event in activity
        ],
    )


def delete_account(session: Session, user: User, password: str) -> Mail:
    """Deletes the person at once. The database then removes every row that belongs to them."""
    if not allow(session, PASSWORD_TRIES, user.email):
        raise TOO_MANY_TRIES
    if not verify_password(password, user.password_hash):
        raise AppError(401, "wrong_password", "That password is not correct.")
    mail = emails.account_deleted(user.email, user.display_name)
    clear(session, PASSWORD_TRIES, user.email)
    session.execute(delete(User).where(User.id == user.id))
    # Records that a deletion happened, but not whose.
    session.add(AuditEvent(user_id=None, action="account_deleted"))
    session.commit()
    return mail
