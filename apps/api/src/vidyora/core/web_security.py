"""Protections that apply to every request."""

from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse

from vidyora.core.settings import Settings

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def add_web_security(app: FastAPI, settings: Settings) -> None:
    allowed_origins = {settings.public_url}
    if settings.environment != "production":
        allowed_origins.add("http://localhost:8100")  # the interactive API page

    @app.middleware("http")
    async def protect(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        # Browsers always say which site a change came from. Refusing other sites stops them
        # from acting as a logged-in student (cross-site request forgery).
        if (
            request.method not in SAFE_METHODS
            and request.headers.get("origin") not in allowed_origins
        ):
            return JSONResponse(
                {"code": "wrong_origin", "message": "This request did not come from VIDYORA."}, 403
            )
        response = await call_next(request)
        # Personal data must not be cached. A live answer already says so, and a little more.
        if "no-store" not in response.headers.get("Cache-Control", ""):
            response.headers["Cache-Control"] = "no-store"
        return response
