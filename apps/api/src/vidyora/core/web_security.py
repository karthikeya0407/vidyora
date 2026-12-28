"""Protections that apply to every request."""

import secrets
from collections.abc import Awaitable, Callable
from typing import Annotated

from fastapi import Depends, FastAPI, Request, Response
from fastapi.responses import JSONResponse

from vidyora.core.settings import Settings, get_settings

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
HEALTH_CHECK = "/health/live"  # the hosting company asks this directly


def get_visitor_address(
    request: Request, settings: Annotated[Settings, Depends(get_settings)]
) -> str | None:
    """The visitor's internet address, or None when nobody trustworthy has told us."""
    if not settings.proxy_secret.get_secret_value():
        return None
    # "protect" below has already made sure that this came from our own website.
    return request.headers.get("x-vidyora-visitor")


VisitorAddress = Annotated[str | None, Depends(get_visitor_address)]


def add_web_security(app: FastAPI, settings: Settings) -> None:
    allowed_origins = {settings.public_url}
    if settings.environment != "production":
        allowed_origins.add("http://localhost:8100")  # the interactive API page

    proxy_secret = settings.proxy_secret.get_secret_value().encode()

    @app.middleware("http")
    async def protect(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        if proxy_secret and request.url.path != HEALTH_CHECK:
            given = request.headers.get("x-vidyora-proxy", "").encode()
            if not secrets.compare_digest(given, proxy_secret):
                return JSONResponse(
                    {"code": "wrong_way_in", "message": "Open VIDYORA on its website."}, 403
                )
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
