"""Web address for the news."""

from datetime import UTC, datetime

from fastapi import APIRouter

from vidyora.modules.identity.dependencies import CurrentUser, DatabaseSession
from vidyora.modules.news.schemas import NewsPage
from vidyora.modules.news.service import listed, sources
from vidyora.modules.planner.router import Today
from vidyora.modules.roadmaps.service import get_roadmap

router = APIRouter(prefix="/news", tags=["news"])


@router.get("")
def read(user: CurrentUser, session: DatabaseSession, today: Today) -> NewsPage:
    roadmap = get_roadmap(session, user.id)
    now = datetime.now(UTC)
    return NewsPage(
        today=today,
        goal=roadmap.goal,
        items=listed(session, roadmap.career.slug if roadmap.career else None, now),
        sources=sources(session, now),
    )
