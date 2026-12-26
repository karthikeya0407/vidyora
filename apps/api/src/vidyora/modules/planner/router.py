"""Web addresses for the study plan. They only ever act on the logged-in person."""

from datetime import date, datetime
from typing import Annotated
from urllib.parse import unquote
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Cookie, Depends

from vidyora.modules.identity.dependencies import CurrentUser, DatabaseSession
from vidyora.modules.planner import service
from vidyora.modules.planner.schemas import (
    BreakInput,
    DoneInput,
    ExamInput,
    FirstInput,
    OwnTaskInput,
    PlanOutput,
)

router = APIRouter(prefix="/plan", tags=["plan"])

USUAL_ZONE = "Asia/Kolkata"


def get_today(zone: Annotated[str | None, Cookie()] = None) -> date:
    """The date where the student is. Browsers outside India send their time zone."""
    try:
        return datetime.now(ZoneInfo(unquote(zone or USUAL_ZONE))).date()
    except ValueError, OSError, ZoneInfoNotFoundError:
        return datetime.now(ZoneInfo(USUAL_ZONE)).date()


Today = Annotated[date, Depends(get_today)]


@router.get("")
def read(user: CurrentUser, session: DatabaseSession, today: Today) -> PlanOutput:
    return service.get_plan(session, user.id, today)


@router.post("/start", status_code=204)
def start(user: CurrentUser, session: DatabaseSession, today: Today) -> None:
    service.start(session, user.id, today)


@router.put("/break", status_code=204)
def take_break(data: BreakInput, user: CurrentUser, session: DatabaseSession, today: Today) -> None:
    service.take_break(session, user.id, data.days, today)


@router.put("/first", status_code=204)
def choose_first(
    data: FirstInput, user: CurrentUser, session: DatabaseSession, today: Today
) -> None:
    service.choose_first(session, user.id, data.first, today)


@router.put("/exam", status_code=204)
def set_exam(data: ExamInput, user: CurrentUser, session: DatabaseSession, today: Today) -> None:
    service.set_exam(session, user.id, data, today)


@router.post("/exam/remove", status_code=204)
def remove_exam(user: CurrentUser, session: DatabaseSession, today: Today) -> None:
    service.set_exam(session, user.id, None, today)


@router.post("/tasks", status_code=204)
def add_own(data: OwnTaskInput, user: CurrentUser, session: DatabaseSession, today: Today) -> None:
    service.add_own(session, user.id, data, today)


@router.post("/tasks/{task_id}/remove", status_code=204)
def remove_own(task_id: UUID, user: CurrentUser, session: DatabaseSession, today: Today) -> None:
    service.remove_own(session, user.id, task_id, today)


@router.put("/tasks/{task_id}", status_code=204)
def mark(task_id: UUID, data: DoneInput, user: CurrentUser, session: DatabaseSession) -> None:
    service.mark(session, user.id, task_id, data.done)


@router.post("/tasks/{task_id}/move", status_code=204)
def move(task_id: UUID, user: CurrentUser, session: DatabaseSession, today: Today) -> None:
    service.move(session, user.id, task_id, today)
