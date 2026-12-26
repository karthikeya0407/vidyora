"""Web addresses for the study plan. They only ever act on the logged-in person."""

from datetime import date, datetime
from typing import Annotated
from urllib.parse import unquote
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Cookie, Depends

from vidyora.modules.identity.dependencies import CurrentUser, DatabaseSession
from vidyora.modules.planner import service
from vidyora.modules.planner.schemas import BreakInput, DoneInput, PlanOutput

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


@router.put("/tasks/{task_id}", status_code=204)
def mark(task_id: UUID, data: DoneInput, user: CurrentUser, session: DatabaseSession) -> None:
    service.mark(session, user.id, task_id, data.done)


@router.post("/tasks/{task_id}/move", status_code=204)
def move(task_id: UUID, user: CurrentUser, session: DatabaseSession, today: Today) -> None:
    service.move(session, user.id, task_id, today)
