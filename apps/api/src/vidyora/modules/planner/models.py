"""The daily study plan.

Row-level security (see the migrations) means PostgreSQL only shows a student their own rows.
"""

from datetime import date, datetime
from uuid import UUID, uuid7

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    SmallInteger,
    String,
    UniqueConstraint,
    false,
)
from sqlalchemy.orm import Mapped, mapped_column

from vidyora.core.database import Base


class PlanDay(Base):
    """A day that has a plan. What it was made from shows when it must be made again."""

    __tablename__ = "plan_days"

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    day: Mapped[date] = mapped_column(primary_key=True)
    # The student's study time then, before a lighter day made it shorter.
    minutes: Mapped[int] = mapped_column(SmallInteger)
    career: Mapped[str | None] = mapped_column(String(60))
    lighter: Mapped[bool] = mapped_column(Boolean)


class PlanTask(Base):
    __tablename__ = "plan_tasks"
    __table_args__ = (UniqueConstraint("user_id", "day", "ref", name="uq_plan_tasks_once_a_day"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid7)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    day: Mapped[date]
    position: Mapped[int] = mapped_column(SmallInteger)
    # What the task is about, such as "resource:ncert-textbooks" or "topic:maths/Percentages".
    ref: Mapped[str] = mapped_column(String(150))
    title: Mapped[str] = mapped_column(String(250))
    detail: Mapped[str] = mapped_column(String(400))
    link: Mapped[str] = mapped_column(String(500))
    minutes: Mapped[int] = mapped_column(SmallInteger)
    # True if the student moved it here from an earlier day.
    moved: Mapped[bool] = mapped_column(Boolean, server_default=false())
    done_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Deleting a PDF also removes the tasks that name it.
    pdf_id: Mapped[UUID | None] = mapped_column(ForeignKey("pdfs.id", ondelete="CASCADE"))

    @property
    def own(self) -> bool:
        """True if the student wrote it. We never drop these."""
        return self.ref.startswith("own:")


class PlanSettings(Base):
    __tablename__ = "plan_settings"
    __table_args__ = (
        CheckConstraint("(exam_name IS NULL) = (exam_day IS NULL)", name="exam_whole"),
    )

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    # One of "goal", "weak" or "reading". Empty means a bit of everything.
    first: Mapped[str | None] = mapped_column(String(20))
    exam_name: Mapped[str | None] = mapped_column(String(100))
    exam_day: Mapped[date | None]


class PlanBreak(Base):
    __tablename__ = "plan_breaks"

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    # The first day after the break.
    back_on: Mapped[date]
