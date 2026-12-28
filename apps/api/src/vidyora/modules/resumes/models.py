"""The resume each student wrote. It holds a phone number and an address, so it is only theirs."""

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from vidyora.core.database import Base


class SavedResume(Base):
    """Row-level security means PostgreSQL only shows a student their own row."""

    __tablename__ = "resumes"

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    # Always read and written as the Resume in schemas.py.
    content: Mapped[dict[str, Any]] = mapped_column(JSONB)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
