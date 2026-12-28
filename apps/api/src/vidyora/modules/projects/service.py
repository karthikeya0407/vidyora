"""Keeps a student's work on our projects. Nobody checks it, and the page says so."""

from collections.abc import Sequence
from functools import lru_cache
from pathlib import Path
from uuid import UUID

from pydantic import TypeAdapter
from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from vidyora.core.errors import AppError
from vidyora.modules.identity.models import User
from vidyora.modules.projects.models import ProjectWork
from vidyora.modules.projects.schemas import (
    ListedProject,
    Project,
    ProjectOutput,
    ProjectsOutput,
    WorkInput,
    WorkOutput,
)
from vidyora.modules.resumes import service as resumes
from vidyora.modules.resumes.schemas import Entry
from vidyora.modules.roadmaps.service import get_roadmap

FILE = Path(__file__).with_name("projects.json")


@lru_cache
def all_projects() -> dict[str, Project]:
    found = TypeAdapter(list[Project]).validate_json(FILE.read_bytes())
    return {one.id: one for one in found}


def _get(project_id: str) -> Project:
    if project_id not in all_projects():
        raise AppError(404, "project_not_found", "We could not find this project.")
    return all_projects()[project_id]


def steps_done(project: Project, keys: Sequence[str]) -> list[str]:
    """In the order of the project, without steps we have since removed."""
    return [step.key for step in project.steps if step.key in keys]


def listed(session: Session, user_id: UUID) -> ProjectsOutput:
    """Projects for the student's goal come first, and small ones before large ones."""
    roadmap = get_roadmap(session, user_id)
    career = roadmap.career.slug if roadmap.career else None
    works = {work.project_id: work for work in all_works(session, user_id)}
    sizes = ["small", "medium", "large"]
    found = []
    for one in sorted(all_projects().values(), key=lambda one: sizes.index(one.size)):
        work = works.get(one.id)
        found.append(
            ListedProject(
                id=one.id,
                title=one.title,
                size=one.size,
                hours=one.hours,
                summary=one.summary,
                for_goal=career in one.careers,
                steps=len(one.steps),
                steps_done=len(steps_done(one, work.steps)) if work else None,
                finished_at=work.finished_at if work else None,
            )
        )
    return ProjectsOutput(
        goal=roadmap.career.title if roadmap.career else None,
        projects=sorted(found, key=lambda one: not one.for_goal),
    )


def read(session: Session, user: User, project_id: str) -> ProjectOutput:
    project = _get(project_id)
    work = session.get(ProjectWork, (user.id, project_id))
    resume = resumes.read(session, user)
    return ProjectOutput(
        project=project,
        work=WorkOutput(
            steps=steps_done(project, work.steps),
            result=work.result,
            link=work.link,
            started_at=work.started_at,
            finished_at=work.finished_at,
        )
        if work
        else None,
        in_resume=any(entry.what == project.title for entry in resume.resume.projects),
    )


def save(session: Session, user_id: UUID, project_id: str, data: WorkInput) -> None:
    project = _get(project_id)
    if data.finished and not data.result:
        raise AppError(422, "no_result", "Write what you made before you finish the project.")
    values = {
        "steps": steps_done(project, data.steps),
        "result": data.result,
        "link": data.link,
        "changed_at": func.now(),
        "finished_at": func.now() if data.finished else None,
    }
    # Correcting a finished project keeps the day it was finished.
    kept = func.coalesce(ProjectWork.finished_at, func.now()) if data.finished else None
    session.execute(
        insert(ProjectWork)
        .values(user_id=user_id, project_id=project_id, **values)
        .on_conflict_do_update(
            index_elements=[ProjectWork.user_id, ProjectWork.project_id],
            set_=values | {"finished_at": kept},
        )
    )
    session.commit()


def remove(session: Session, user_id: UUID, project_id: str) -> None:
    session.execute(delete(ProjectWork).filter_by(user_id=user_id, project_id=project_id))
    session.commit()


def add_to_resume(session: Session, user: User, project_id: str) -> None:
    project = _get(project_id)
    work = session.get(ProjectWork, (user.id, project_id))
    if work is None or work.finished_at is None:
        raise AppError(409, "not_finished", "Finish the project before you add it to your resume.")
    resumes.add_project(
        session,
        user,
        Entry(
            what=project.title,
            where=work.link,
            when=f"{work.finished_at:%B %Y}",
            details=work.result,
        ),
    )


def all_works(session: Session, user_id: UUID) -> Sequence[ProjectWork]:
    return session.scalars(
        select(ProjectWork)
        .where(ProjectWork.user_id == user_id)
        .order_by(ProjectWork.started_at, ProjectWork.project_id)
    ).all()
