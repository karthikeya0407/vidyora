"""Web addresses for the Resume page. The PDF is made in the student's own browser."""

from fastapi import APIRouter

from vidyora.modules.identity.dependencies import CurrentUser, DatabaseSession
from vidyora.modules.resumes import service
from vidyora.modules.resumes.schemas import Resume, ResumeOutput

router = APIRouter(prefix="/resume", tags=["resume"])


@router.get("")
def read(user: CurrentUser, session: DatabaseSession) -> ResumeOutput:
    return service.read(session, user)


@router.put("", status_code=204)
def save(data: Resume, user: CurrentUser, session: DatabaseSession) -> None:
    service.save(session, user.id, data)


@router.post("/start-again")
def start_again(user: CurrentUser, session: DatabaseSession) -> ResumeOutput:
    """Deletes the saved resume and answers with a new start."""
    return service.start_again(session, user)
