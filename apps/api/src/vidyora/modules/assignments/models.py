"""What students write for our tasks, and the feedback on it.

Row-level security (see the migrations) means PostgreSQL only shows a student their own rows.
"""

from datetime import datetime
from uuid import UUID, uuid7

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String, Text, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from vidyora.core.database import Base

Moment = DateTime(timezone=True)


class Writing(Base):
    __tablename__ = "writings"
    __table_args__ = (
        Index("ix_writings_user_id_changed_at", "user_id", "changed_at"),
        Index(
            "uq_writings_one_draft",
            "user_id",
            "task",
            unique=True,
            postgresql_where=text("handed_in_at IS NULL"),
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid7)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    # An id from tasks.json.
    task: Mapped[str] = mapped_column(String(40))
    text: Mapped[str] = mapped_column(Text)
    # The points of the good-answer list that the student ticked, word for word.
    checks: Mapped[list[str]] = mapped_column(JSONB)
    started_at: Mapped[datetime] = mapped_column(Moment, server_default=func.now())
    changed_at: Mapped[datetime] = mapped_column(Moment, server_default=func.now())
    # Empty while it is a draft. After that the text never changes.
    handed_in_at: Mapped[datetime | None] = mapped_column(Moment)
    feedback: Mapped[str | None] = mapped_column(Text)
    # True for a sample, which no AI wrote. Empty when there is no feedback.
    feedback_practice: Mapped[bool | None] = mapped_column(Boolean)
    # False if the AI ran out of room.
    feedback_finished: Mapped[bool | None] = mapped_column(Boolean)
