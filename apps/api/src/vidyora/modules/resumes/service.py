"""Keeps one resume for each student. No AI is used, and nothing is made up."""

from uuid import UUID

from sqlalchemy import delete, func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from vidyora.core.errors import AppError
from vidyora.modules.identity.models import User
from vidyora.modules.profiles.service import get_profile
from vidyora.modules.resumes.models import SavedResume
from vidyora.modules.resumes.schemas import ENTRY_LIMIT, Entry, Resume, ResumeOutput


def read(session: Session, user: User) -> ResumeOutput:
    row = session.get(SavedResume, user.id)
    if row:
        return ResumeOutput(resume=Resume.model_validate(row.content), saved=True)
    return ResumeOutput(resume=from_profile(session, user), saved=False)


def from_profile(session: Session, user: User) -> Resume:
    """What the student already told us, so they don't have to type it again."""
    profile = get_profile(session, user.id)
    studies = profile.studies
    # A researcher described the research here, not the course.
    course = studies.education_detail if studies.education_level != "doctorate" else None
    return Resume(
        name=user.display_name,
        email=user.email if len(user.email) <= 120 else "",
        city=", ".join(filter(None, [profile.place.city, profile.place.region]))[:120],
        education=[Entry(what=course, details=studies.stream or "")] if course else [],
        # Someone who marked a skill "beginner" can still add it themselves.
        skills=_join([one.label for one in profile.skills.skills if one.level != "beginner"]),
        languages=profile.learning.language or "",
    )


def _join(labels: list[str], limit: int = 600) -> str:
    """As many whole skills as fit."""
    text = ""
    for label in labels:
        longer = f"{text}, {label}" if text else label
        if len(longer) > limit:
            break
        text = longer
    return text


def save(session: Session, user_id: UUID, resume: Resume) -> None:
    values = {"content": resume.model_dump(), "updated_at": func.now()}
    session.execute(
        insert(SavedResume)
        .values(user_id=user_id, **values)
        .on_conflict_do_update(index_elements=[SavedResume.user_id], set_=values)
    )
    session.commit()


def add_project(session: Session, user: User, entry: Entry) -> None:
    """Puts it first. Never changes a project that is already there."""
    resume = read(session, user).resume
    if any(one.what == entry.what for one in resume.projects):
        raise AppError(409, "already_in_resume", "This project is already in your resume.")
    if len(resume.projects) >= ENTRY_LIMIT:
        raise AppError(
            409,
            "resume_full",
            f"Your resume already has {ENTRY_LIMIT} projects. Remove one there first.",
        )
    resume.projects.insert(0, entry)
    save(session, user.id, resume)


def start_again(session: Session, user: User) -> ResumeOutput:
    session.execute(delete(SavedResume).where(SavedResume.user_id == user.id))
    session.commit()
    return ResumeOutput(resume=from_profile(session, user), saved=False)
