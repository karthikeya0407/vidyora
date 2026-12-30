"""Rules for creating accounts and logging in."""

from datetime import UTC, date, datetime, timedelta
from uuid import UUID, uuid7

from sqlalchemy import Engine, delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, joinedload

from vidyora.core.errors import AppError
from vidyora.core.mail import Mail, Mailer
from vidyora.modules.identity import emails
from vidyora.modules.identity.models import AuditEvent, EmailToken, LoginSession, User
from vidyora.modules.identity.passwords import check_strength, hash_password, verify_password
from vidyora.modules.identity.rate_limits import (
    EVERYONE,
    NEW_ACCOUNT_EMAILS,
    RESET_EMAILS,
    Limit,
    allow_email,
    allow_password,
    clear_password,
    is_used_up,
)
from vidyora.modules.identity.schemas import LoginInput, RegisterInput
from vidyora.modules.identity.tokens import fingerprint, new_token

ADULT_AGE = 18
SESSION_LIFETIME = timedelta(days=30)
SESSION_IDLE_LIMIT = timedelta(days=7)
LAST_SEEN_PRECISION = timedelta(minutes=10)
VERIFY_LIFETIME = timedelta(hours=24)
RESET_LIFETIME = timedelta(hours=1)
UNCONFIRMED_LIFETIME = timedelta(days=7)

WRONG_LOGIN = AppError(401, "wrong_login", "The email or password is not correct.")
BAD_LINK = AppError(400, "bad_link", "This link has expired or was already used.")
NO_EMAILS_LEFT = AppError(
    503, "no_emails_left", "VIDYORA can’t send more emails today. Try again tomorrow."
)
TOO_MANY_TRIES = AppError(429, "too_many_tries", "Too many tries. Wait 15 minutes, then try again.")


def age_on(birth_date: date, today: date) -> int:
    had_birthday = (today.month, today.day) >= (birth_date.month, birth_date.day)
    return today.year - birth_date.year - (0 if had_birthday else 1)


def _record(session: Session, user_id: UUID, action: str) -> None:
    session.add(AuditEvent(user_id=user_id, action=action))


def _create_email_token(session: Session, user_id: UUID, purpose: str, lifetime: timedelta) -> str:
    # Asking again cancels earlier links.
    session.execute(
        delete(EmailToken).where(EmailToken.user_id == user_id, EmailToken.purpose == purpose)
    )
    token = new_token()
    session.add(
        EmailToken(
            token_hash=fingerprint(token),
            user_id=user_id,
            purpose=purpose,
            expires_at=datetime.now(UTC) + lifetime,
        )
    )
    return token


def check_emails_left(session: Session, everyone: Limit) -> None:
    """The same answer for every address, so it says nothing about who has an account."""
    if is_used_up(session, everyone, EVERYONE):
        raise NO_EMAILS_LEFT


def register(session: Session, data: RegisterInput, public_url: str) -> Mail | None:
    """Creates an unconfirmed account and returns the email to send, if any."""
    today = datetime.now(UTC).date()
    if not date(1900, 1, 1) <= data.birth_date <= today:
        raise AppError(422, "invalid_birth_date", "Check your date of birth.")
    if age_on(data.birth_date, today) < ADULT_AGE:
        raise AppError(
            403,
            "adults_only",
            "VIDYORA is open only to people aged 18 or over for now. We have not saved your "
            "details.",
        )
    check_strength(data.password, data.email)
    check_emails_left(session, NEW_ACCOUNT_EMAILS)
    password_hash = hash_password(data.password)
    if not allow_email(session, data.email, NEW_ACCOUNT_EMAILS):
        return None

    # Somebody may have typed a stranger's address, so we do not keep it for long.
    session.execute(
        delete(User).where(
            User.email_verified_at.is_(None),
            User.created_at < func.now() - UNCONFIRMED_LIFETIME,
        )
    )
    # Until an address is confirmed nobody owns it, so a newer registration replaces an older one.
    new = insert(User).values(
        id=uuid7(),
        email=data.email,
        display_name=data.display_name,
        password_hash=password_hash,
        adult_confirmed_at=func.now(),
    )
    user_id = session.execute(
        new.on_conflict_do_update(
            index_elements=[User.email],
            set_={
                "display_name": new.excluded.display_name,
                "password_hash": new.excluded.password_hash,
                "adult_confirmed_at": new.excluded.adult_confirmed_at,
                "created_at": func.now(),
            },
            where=User.email_verified_at.is_(None),
        ).returning(User.id)
    ).scalar_one_or_none()

    if user_id is None:
        existing = session.scalars(select(User).where(User.email == data.email)).one()
        return emails.already_registered(existing.email, existing.display_name, public_url)

    token = _create_email_token(session, user_id, "verify_email", VERIFY_LIFETIME)
    _record(session, user_id, "registered")
    session.commit()
    return emails.verify_email(data.email, public_url, token)


def _start_session(session: Session, user: User, action: str, address: str | None) -> str:
    token = new_token()
    now = datetime.now(UTC)
    session.execute(delete(LoginSession).where(LoginSession.expires_at < now))
    session.add(
        LoginSession(
            token_hash=fingerprint(token), user_id=user.id, expires_at=now + SESSION_LIFETIME
        )
    )
    clear_password(session, user.email, address)
    _record(session, user.id, action)
    session.commit()
    return token


def verify_email(
    session: Session, token: str, password: str, address: str | None
) -> tuple[User, str]:
    """Confirms the address. The password proves this is the person who registered."""
    user = session.scalars(
        select(User)
        .join(EmailToken, EmailToken.user_id == User.id)
        .where(
            EmailToken.token_hash == fingerprint(token),
            EmailToken.purpose == "verify_email",
            EmailToken.expires_at > func.now(),
        )
    ).one_or_none()
    if user is None:
        raise BAD_LINK
    checked_hash = user.password_hash
    if not allow_password(session, user.email, address):
        raise TOO_MANY_TRIES
    if not verify_password(password, checked_hash):
        raise AppError(401, "wrong_password", "That password is not correct.")

    # Deleting the token is what "uses" the link, so two clicks at once cannot both succeed.
    used = session.execute(
        delete(EmailToken)
        .where(EmailToken.token_hash == fingerprint(token))
        .returning(EmailToken.user_id)
    ).scalar_one_or_none()
    confirmed = session.execute(
        update(User)
        .where(User.id == user.id, User.password_hash == checked_hash)
        .values(email_verified_at=func.now())
        .returning(User.id)
    ).scalar_one_or_none()
    if used is None or confirmed is None:
        session.rollback()
        raise BAD_LINK
    return user, _start_session(session, user, "email_verified", address)


def login(
    session: Session, data: LoginInput, public_url: str, address: str | None
) -> tuple[User, str] | Mail | None:
    """Returns the person and their session token, or an email to send if still unconfirmed."""
    if not allow_password(session, data.email, address):
        raise TOO_MANY_TRIES
    user = session.scalars(select(User).where(User.email == data.email)).one_or_none()
    if not verify_password(data.password, user.password_hash if user else None) or user is None:
        if user is not None:
            _record(session, user.id, "login_failed")
            session.commit()
        raise WRONG_LOGIN
    if user.email_verified_at is None:
        user_id = user.id
        check_emails_left(session, NEW_ACCOUNT_EMAILS)
        if not allow_email(session, data.email, NEW_ACCOUNT_EMAILS):
            return None
        token = _create_email_token(session, user_id, "verify_email", VERIFY_LIFETIME)
        session.commit()
        return emails.verify_email(data.email, public_url, token)
    return user, _start_session(session, user, "logged_in", address)


def find_session_user(session: Session, token: str) -> User | None:
    now = datetime.now(UTC)
    login_session = session.scalars(
        select(LoginSession)
        .options(joinedload(LoginSession.user))
        .where(
            LoginSession.token_hash == fingerprint(token),
            LoginSession.expires_at > now,
            LoginSession.last_seen_at > now - SESSION_IDLE_LIMIT,
        )
    ).one_or_none()
    if login_session is None:
        return None
    user = login_session.user
    if login_session.last_seen_at < now - LAST_SEEN_PRECISION:
        login_session.last_seen_at = now
        session.commit()
    return user


def logout(session: Session, token: str) -> None:
    session.execute(delete(LoginSession).where(LoginSession.token_hash == fingerprint(token)))
    session.commit()


def logout_everywhere(session: Session, user: User) -> None:
    session.execute(delete(LoginSession).where(LoginSession.user_id == user.id))
    _record(session, user.id, "logged_out_everywhere")
    session.commit()


def send_reset_email(engine: Engine, mailer: Mailer, email: str, public_url: str) -> None:
    """Runs after the visitor has been answered, so timing gives nothing away."""
    with Session(engine) as session:
        user = session.scalars(select(User).where(User.email == email)).one_or_none()
        if user is None or not allow_email(session, email, RESET_EMAILS):
            return
        # Before an address is confirmed, a stranger may have chosen the name.
        name = user.display_name if user.email_verified_at else None
        token = _create_email_token(session, user.id, "reset_password", RESET_LIFETIME)
        session.commit()
    mailer.send(emails.reset_password(email, name, public_url, token))


def reset_password(
    session: Session, token: str, password: str, public_url: str, address: str | None
) -> Mail:
    user = session.scalars(
        select(User)
        .join(EmailToken, EmailToken.user_id == User.id)
        .where(
            EmailToken.token_hash == fingerprint(token),
            EmailToken.purpose == "reset_password",
            EmailToken.expires_at > func.now(),
        )
    ).one_or_none()
    if user is None:
        raise BAD_LINK
    check_strength(password, user.email)
    password_hash = hash_password(password)
    used = session.execute(
        delete(EmailToken)
        .where(EmailToken.token_hash == fingerprint(token))
        .returning(EmailToken.user_id)
    ).scalar_one_or_none()
    if used is None:
        raise BAD_LINK

    user.password_hash = password_hash
    name = user.display_name if user.email_verified_at else None
    # Receiving the link proves the address belongs to this person.
    user.email_verified_at = user.email_verified_at or datetime.now(UTC)
    # Anyone who got in with the old password is thrown out, and other links stop working.
    session.execute(delete(LoginSession).where(LoginSession.user_id == user.id))
    session.execute(delete(EmailToken).where(EmailToken.user_id == user.id))
    clear_password(session, user.email, address)
    _record(session, user.id, "password_reset")
    mail = emails.password_changed(user.email, name, public_url)
    session.commit()
    return mail
