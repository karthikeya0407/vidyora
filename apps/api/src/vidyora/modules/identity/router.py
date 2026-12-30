"""Web addresses for accounts and login."""

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Response
from sqlalchemy import Engine

from vidyora.core.database import get_engine
from vidyora.core.errors import AppError
from vidyora.core.mail import Mail, Mailer, get_mailer
from vidyora.core.settings import Settings
from vidyora.core.web_security import VisitorAddress
from vidyora.modules.identity import service
from vidyora.modules.identity.dependencies import (
    AppSettings,
    CurrentUser,
    DatabaseSession,
    SessionToken,
    clear_session_cookie,
    cookie_name,
)
from vidyora.modules.identity.models import User
from vidyora.modules.identity.rate_limits import (
    ACCOUNT_EMAILS_FROM_ADDRESS,
    ACCOUNT_EMAILS_FROM_ADDRESS_A_DAY,
    PASSWORD_TRIES_FROM_ADDRESS,
    RESET_EMAILS,
    allow_address,
)
from vidyora.modules.identity.schemas import (
    Accepted,
    CurrentUserOutput,
    ForgotPasswordInput,
    LoginInput,
    RegisterInput,
    ResetPasswordInput,
    VerifyEmailInput,
)

router = APIRouter(prefix="/auth", tags=["accounts"])
AppMailer = Annotated[Mailer, Depends(get_mailer)]


TOO_MANY_FROM_ADDRESS = AppError(
    429, "too_many_tries", "Too many tries from your internet connection. Try again in an hour."
)

TOO_MANY_TODAY = AppError(
    429, "too_many_tries", "Too many tries from your internet connection. Try again tomorrow."
)


def limit_passwords(session: DatabaseSession, address: VisitorAddress) -> None:
    if not allow_address(session, PASSWORD_TRIES_FROM_ADDRESS, address):
        raise TOO_MANY_FROM_ADDRESS


def limit_emails(session: DatabaseSession, address: VisitorAddress) -> None:
    if not allow_address(session, ACCOUNT_EMAILS_FROM_ADDRESS, address):
        raise TOO_MANY_FROM_ADDRESS
    if not allow_address(session, ACCOUNT_EMAILS_FROM_ADDRESS_A_DAY, address):
        raise TOO_MANY_TODAY


def _set_cookie(response: Response, settings: Settings, token: str) -> None:
    response.set_cookie(
        cookie_name(settings),
        token,
        max_age=int(service.SESSION_LIFETIME.total_seconds()),
        httponly=True,  # scripts on the page cannot read it
        secure=settings.environment == "production",
        samesite="lax",
        path="/",
    )


def _describe(user: User) -> CurrentUserOutput:
    return CurrentUserOutput(
        id=user.id, display_name=user.display_name, email=user.email, role=user.role
    )


@router.post("/register", status_code=202, dependencies=[Depends(limit_emails)])
def register(
    data: RegisterInput,
    session: DatabaseSession,
    settings: AppSettings,
    mailer: AppMailer,
    tasks: BackgroundTasks,
) -> Accepted:
    mail = service.register(session, data, settings.public_url)
    if mail:
        tasks.add_task(mailer.send, mail)
    return Accepted()


@router.post("/verify-email", dependencies=[Depends(limit_passwords)])
def verify_email(
    data: VerifyEmailInput,
    response: Response,
    session: DatabaseSession,
    settings: AppSettings,
    address: VisitorAddress,
) -> CurrentUserOutput:
    user, token = service.verify_email(session, data.token, data.password, address)
    _set_cookie(response, settings, token)
    return _describe(user)


@router.post("/login", dependencies=[Depends(limit_passwords)])
def login(
    data: LoginInput,
    response: Response,
    session: DatabaseSession,
    settings: AppSettings,
    mailer: AppMailer,
    old_token: SessionToken,
    address: VisitorAddress,
) -> CurrentUserOutput:
    result = service.login(session, data, settings.public_url, address)
    if result is None or isinstance(result, Mail):
        if result:
            # Sent now, not in the background: background work is skipped when we raise an error.
            mailer.send(result)
        raise AppError(
            403, "email_not_confirmed", "Confirm your email first. Check your inbox for our link."
        )
    user, token = result
    if old_token:
        service.logout(session, old_token)
    _set_cookie(response, settings, token)
    return _describe(user)


@router.get("/me")
def me(user: CurrentUser) -> CurrentUserOutput:
    return _describe(user)


@router.post("/logout", status_code=204)
def logout(
    response: Response, session: DatabaseSession, settings: AppSettings, token: SessionToken
) -> None:
    if token:
        service.logout(session, token)
    clear_session_cookie(response, settings)


@router.post("/logout-everywhere", status_code=204)
def logout_everywhere(
    response: Response, session: DatabaseSession, settings: AppSettings, user: CurrentUser
) -> None:
    service.logout_everywhere(session, user)
    clear_session_cookie(response, settings)


@router.post("/forgot-password", status_code=202, dependencies=[Depends(limit_emails)])
def forgot_password(
    data: ForgotPasswordInput,
    session: DatabaseSession,
    settings: AppSettings,
    mailer: AppMailer,
    engine: Annotated[Engine, Depends(get_engine)],
    tasks: BackgroundTasks,
) -> Accepted:
    service.check_emails_left(session, RESET_EMAILS)
    tasks.add_task(service.send_reset_email, engine, mailer, data.email, settings.public_url)
    return Accepted()


@router.post("/reset-password", status_code=204, dependencies=[Depends(limit_passwords)])
def reset_password(
    data: ResetPasswordInput,
    session: DatabaseSession,
    settings: AppSettings,
    mailer: AppMailer,
    tasks: BackgroundTasks,
    address: VisitorAddress,
) -> None:
    mail = service.reset_password(session, data.token, data.password, settings.public_url, address)
    tasks.add_task(mailer.send, mail)
