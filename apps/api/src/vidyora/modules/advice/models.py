"""A student's permission to use the AI, and what they asked it.

Row-level security (see the migration) means PostgreSQL only shows a student their own rows.
"""

from datetime import datetime
from uuid import UUID, uuid7

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from vidyora.core.database import Base

Moment = DateTime(timezone=True)


class AIPermission(Base):
    __tablename__ = "ai_permissions"

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    # Permission is for one company. If VIDYORA changes company, we must ask again.
    company: Mapped[str] = mapped_column(String(60))
    agreed_at: Mapped[datetime] = mapped_column(Moment, server_default=func.now())


class AdviceEntry(Base):
    __tablename__ = "advice_entries"
    __table_args__ = (Index("ix_advice_entries_user_id_created_at", "user_id", "created_at"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid7)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    career_slug: Mapped[str] = mapped_column(String(60))
    question: Mapped[str] = mapped_column(String(500))
    answer: Mapped[str] = mapped_column(Text)
    # The official steps the answer is about. We show those facts ourselves, word for word.
    fact_keys: Mapped[list[str]] = mapped_column(ARRAY(String(60)))
    # A practice answer was not written by an AI.
    practice: Mapped[bool] = mapped_column(Boolean)
    created_at: Mapped[datetime] = mapped_column(Moment, server_default=func.now())
