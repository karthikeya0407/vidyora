"""Web addresses for the projects. They only ever act on the logged-in person."""

from fastapi import APIRouter

from vidyora.modules.identity.dependencies import CurrentUser, DatabaseSession
from vidyora.modules.projects import service
from vidyora.modules.projects.schemas import ProjectOutput, ProjectsOutput, WorkInput

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("")
def read_all(user: CurrentUser, session: DatabaseSession) -> ProjectsOutput:
    return service.listed(session, user.id)


@router.get("/{project_id}")
def read(project_id: str, user: CurrentUser, session: DatabaseSession) -> ProjectOutput:
    return service.read(session, user, project_id)


@router.put("/{project_id}/work", status_code=204)
def save(project_id: str, data: WorkInput, user: CurrentUser, session: DatabaseSession) -> None:
    service.save(session, user.id, project_id, data)


@router.post("/{project_id}/remove-work", status_code=204)
def remove(project_id: str, user: CurrentUser, session: DatabaseSession) -> None:
    service.remove(session, user.id, project_id)


@router.post("/{project_id}/add-to-resume", status_code=204)
def add_to_resume(project_id: str, user: CurrentUser, session: DatabaseSession) -> None:
    service.add_to_resume(session, user, project_id)
