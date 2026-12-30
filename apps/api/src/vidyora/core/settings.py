"""Reads settings from environment variables. Docker Compose fills them from the .env file."""

from functools import lru_cache
from typing import Annotated, Literal, Self

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings
from sqlalchemy import URL


class Settings(BaseSettings):
    environment: Literal["development", "test", "production"] = "development"

    postgres_user: str
    # SecretStr hides the value if settings are ever printed or logged.
    postgres_password: SecretStr
    postgres_db: str
    postgres_host: str = "db"
    postgres_port: int = 5432
    # "require" encrypts the connection. Needed as soon as the database is on another computer.
    postgres_sslmode: Literal["prefer", "require", "verify-full"] = "prefer"

    # Given only to the process that prepares the database, never to the running backend.
    app_db_password: SecretStr = SecretStr("")

    # The address people type to reach the website. Email links are built from it.
    public_url: str = "http://localhost:3100"

    smtp_host: str = "mail"
    smtp_port: int = 1025
    smtp_username: str = ""
    smtp_password: SecretStr = SecretStr("")
    # Sends through Brevo's web address instead. Free hosts block the usual email ports.
    brevo_api_key: SecretStr = SecretStr("")
    # What the email company sends in a day. Brevo's free plan sends 300.
    emails_a_day: Annotated[int, Field(ge=10)] = 300
    mail_from: str = "VIDYORA <no-reply@vidyora.localhost>"

    # Without a key there are only practice answers, and in production no AI at all.
    ai_api_key: SecretStr = SecretStr("")
    ai_monthly_limit_usd: Annotated[float, Field(ge=0, le=1000)] = 5

    # Known only to our website and backend. With it, the backend refuses everyone else and
    # believes the website about a visitor's internet address.
    proxy_secret: SecretStr = SecretStr("")

    # Free hosting has little space, so these can be made smaller there.
    pdf_largest_mb: Annotated[int, Field(ge=1, le=20)] = 20
    pdf_space_mb: Annotated[int, Field(ge=1, le=100)] = 100
    # No more PDFs and photos once the database is this large, so that there is always room left
    # for everyone's written work. Neon's free plan ends at 1 GB.
    files_until_mb: Annotated[int, Field(ge=1)] = 800

    # A very small server cannot do the full password protection for several people at once.
    # This uses the least that OWASP recommends (19 MB of memory, 2 rounds) instead of 64 MB and 3.
    light_passwords: bool = False

    # Reads the news inside the backend, for a host that runs only one program.
    news_in_backend: bool = False

    @model_validator(mode="after")
    def production_must_be_secure(self) -> Self:
        if self.environment == "production":
            if not self.public_url.startswith("https://"):
                raise ValueError("PUBLIC_URL must start with https:// in production")
            if not (self.smtp_username or self.brevo_api_key.get_secret_value()):
                raise ValueError("SMTP_USERNAME or BREVO_API_KEY is required in production")
            if len(self.proxy_secret.get_secret_value()) < 32:
                raise ValueError("PROXY_SECRET needs at least 32 characters in production")
            if self.postgres_sslmode == "prefer":
                raise ValueError("POSTGRES_SSLMODE must be require or verify-full in production")
        return self

    @property
    def database_url(self) -> URL:
        return URL.create(
            "postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
            query={"sslmode": self.postgres_sslmode},
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
