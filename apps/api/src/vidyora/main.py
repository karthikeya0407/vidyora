"""Starting point of the backend."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from threading import Thread

from fastapi import FastAPI

from vidyora.core.errors import add_error_handlers
from vidyora.core.request_size import MB, RequestSize
from vidyora.core.settings import get_settings
from vidyora.core.web_security import add_web_security
from vidyora.modules.admissions.router import router as admissions_router
from vidyora.modules.assignments.router import router as assignments_router
from vidyora.modules.careers.router import router as careers_router
from vidyora.modules.chat.router import router as chat_router
from vidyora.modules.chat.schemas import LARGEST_MESSAGE
from vidyora.modules.exam_calendar.router import router as exam_calendar_router
from vidyora.modules.identity.router import router as identity_router
from vidyora.modules.jobs.router import router as jobs_router
from vidyora.modules.library.router import router as library_router
from vidyora.modules.news.router import router as news_router
from vidyora.modules.news.worker import main as read_news
from vidyora.modules.pdfs.router import router as pdfs_router
from vidyora.modules.planner.router import router as planner_router
from vidyora.modules.practice.router import router as practice_router
from vidyora.modules.privacy.router import router as privacy_router
from vidyora.modules.profiles.router import router as profiles_router
from vidyora.modules.projects.router import router as projects_router
from vidyora.modules.resumes.router import router as resumes_router
from vidyora.modules.roadmaps.router import router as roadmaps_router
from vidyora.modules.scholarships.router import router as scholarships_router
from vidyora.modules.skills.router import router as skills_router
from vidyora.modules.system.router import router as system_router


@asynccontextmanager
async def _with_news(_app: FastAPI) -> AsyncIterator[None]:
    # Ends by itself when the backend stops.
    Thread(target=read_news, daemon=True, name="news").start()
    yield


def create_app() -> FastAPI:
    # The interactive API page is useful while building, but stays off in production.
    settings = get_settings()
    show_docs = settings.environment != "production"
    app = FastAPI(
        title="VIDYORA API",
        version="0.1.0",
        docs_url="/docs" if show_docs else None,
        redoc_url=None,
        openapi_url="/openapi.json" if show_docs else None,
        lifespan=_with_news if settings.news_in_backend else None,
    )
    add_error_handlers(app)
    add_web_security(app, settings)
    # Added last, so it comes first. These two read their request only after checking the login.
    app.add_middleware(
        RequestSize,
        larger={"/pdfs": settings.pdf_largest_mb * MB, "/chats/messages": LARGEST_MESSAGE},
    )
    app.include_router(system_router)
    app.include_router(identity_router)
    app.include_router(profiles_router)
    app.include_router(careers_router)
    app.include_router(jobs_router)
    app.include_router(roadmaps_router)
    app.include_router(library_router)
    app.include_router(scholarships_router)
    app.include_router(exam_calendar_router)
    app.include_router(admissions_router)
    app.include_router(news_router)
    app.include_router(skills_router)
    app.include_router(resumes_router)
    app.include_router(projects_router)
    app.include_router(pdfs_router)
    app.include_router(practice_router)
    app.include_router(planner_router)
    app.include_router(assignments_router)
    app.include_router(chat_router)
    app.include_router(privacy_router)
    return app


app = create_app()
