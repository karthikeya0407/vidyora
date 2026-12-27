"""Web address for the exam calendar.

Adding an exam to the plan uses the planner's own address.
"""

from fastapi import APIRouter

from vidyora.modules.exam_calendar.schemas import CalendarOutput
from vidyora.modules.exam_calendar.service import listed
from vidyora.modules.identity.dependencies import CurrentUser, DatabaseSession
from vidyora.modules.planner.router import Today
from vidyora.modules.planner.service import saved_exam
from vidyora.modules.roadmaps.service import get_roadmap

router = APIRouter(prefix="/exam-calendar", tags=["exam calendar"])


@router.get("")
def read(user: CurrentUser, session: DatabaseSession, today: Today) -> CalendarOutput:
    roadmap = get_roadmap(session, user.id)
    return CalendarOutput(
        today=today,
        goal=roadmap.goal,
        career=roadmap.career.slug if roadmap.career else None,
        planned=saved_exam(session, user.id, today),
        exams=listed(today),
    )
