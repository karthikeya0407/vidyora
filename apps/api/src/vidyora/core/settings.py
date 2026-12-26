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

    # Given only to the process that prepares the database, never to the running backend.
    app_db_password: SecretStr = SecretStr("")

    # The address people type to reach the website. Email links are built from it.
    public_url: str = "http://localhost:3100"

    smtp_host: str = "mail"
    smtp_port: int = 1025
    smtp_username: str = ""
    smtp_password: SecretStr = SecretStr("")
    mail_from: str = "VIDYORA <no-reply@vidyora.localhost>"

    # Without a key there are only practice answers, and in production no AI at all.
    ai_api_key: SecretStr = SecretStr("")
    ai_monthly_limit_usd: Annotated[float, Field(ge=0, le=1000)] = 5

    @model_validator(mode="after")
    def production_must_be_secure(self) -> Self:
        if self.environment == "production":
            if not self.public_url.startswith("https://"):
                raise ValueError("PUBLIC_URL must start with https:// in production")
            if not self.smtp_username:
                raise ValueError("SMTP_USERNAME is required in production")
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
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
