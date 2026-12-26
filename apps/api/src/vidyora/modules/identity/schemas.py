"""Shapes of the data the account pages send and receive."""

from datetime import date
from typing import Annotated
from uuid import UUID

from pydantic import AfterValidator, BaseModel, EmailStr, Field, StringConstraints

from vidyora.modules.identity.passwords import MAX_LENGTH, MIN_LENGTH

Email = Annotated[EmailStr, AfterValidator(str.lower)]
Name = Annotated[
    str,
    # The pattern keeps line breaks and other control characters out of emails and pages.
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=80, pattern=r"^[^\x00-\x1f\x7f<>]+$"
    ),
]
NewPassword = Annotated[str, Field(min_length=MIN_LENGTH, max_length=MAX_LENGTH)]
TypedPassword = Annotated[str, Field(min_length=1, max_length=MAX_LENGTH)]
Token = Annotated[str, Field(min_length=20, max_length=100)]


class RegisterInput(BaseModel):
    display_name: Name
    email: Email
    password: NewPassword
    birth_date: date


class LoginInput(BaseModel):
    email: Email
    password: TypedPassword


class VerifyEmailInput(BaseModel):
    token: Token
    password: TypedPassword


class ForgotPasswordInput(BaseModel):
    email: Email


class ResetPasswordInput(BaseModel):
    token: Token
    password: NewPassword


class Accepted(BaseModel):
    """Deliberately the same whether or not the account exists."""

    message: str = "Check your email for the next step."


class CurrentUserOutput(BaseModel):
    id: UUID
    display_name: str
    email: str
    role: str
