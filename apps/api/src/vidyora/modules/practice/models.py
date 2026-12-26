"""Practice tests a student has started or finished.

Row-level security (see the migrations) means PostgreSQL only shows a student their own rows.
"""

from datetime import datetime
from typing import Any
from uuid import UUID, uuid7

from sqlalchemy import DateTime, ForeignKey, Index, SmallInteger, String, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from vidyora.core.database import Base

Moment = DateTime(timezone=True)


class PracticeTest(Base):
    __tablename__ = "practice_tests"
    __table_args__ = (
        Index("ix_practice_tests_user_id_started_at", "user_id", "started_at"),
        Index(
            "uq_practice_tests_one_open",
            "user_id",
            unique=True,
            postgresql_where=text("finished_at IS NULL"),
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid7)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    # The id of a subject, or of an exam when the test has parts.
    subject: Mapped[str] = mapped_column(String(20))
    # Ids from questions.json, in the order they are shown.
    questions: Mapped[list[str]] = mapped_column(JSONB)
    # The place of the chosen option, for each question that has an answer.
    answers: Mapped[dict[str, int]] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))
    started_at: Mapped[datetime] = mapped_column(Moment, server_default=func.now())
    # Only for exams: the name, the number of questions, the marks and the minutes of each part.
    parts: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONB)
    # The part that is open now, counted from 0.
    part: Mapped[int] = mapped_column(SmallInteger, server_default=text("0"))
    # When the open part ends. Empty when the student chose to work without a clock.
    ends_at: Mapped[datetime | None] = mapped_column(Moment)
    finished_at: Mapped[datetime | None] = mapped_column(Moment)
