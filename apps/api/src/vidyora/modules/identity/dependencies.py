"""Lets any page of the backend ask "who is logged in?"."""

from typing import Annotated

from fastapi import Depends, Request, Response
from sqlalchemy.orm import Session

from vidyora.core.database import act_as, get_session
from vidyora.core.errors import AppError
from vidyora.core.settings import Settings, get_settings
from vidyora.modules.identity.models import User
from vidyora.modules.identity.service import find_session_user

DatabaseSession = Annotated[Session, Depends(get_session)]
AppSettings = Annotated[Settings, Depends(get_settings)]


def cookie_name(settings: Settings) -> str:
    # Browsers accept a "__Host-" cookie only over HTTPS and only from this exact site.
    return "__Host-session" if settings.environment == "production" else "vidyora_session"


def clear_session_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        cookie_name(settings),
        httponly=True,
        secure=settings.environment == "production",
        samesite="lax",
        path="/",
    )


def get_session_token(request: Request, settings: AppSettings) -> str | None:
    return request.cookies.get(cookie_name(settings))


SessionToken = Annotated[str | None, Depends(get_session_token)]


def get_current_user(session: DatabaseSession, token: SessionToken) -> User:
    user = find_session_user(session, token) if token else None
    if user is None:
        raise AppError(401, "not_logged_in", "Log in to continue.")
    act_as(session, user.id)
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
