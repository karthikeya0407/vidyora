"""Database tables for what a student tells us about themselves.

Row-level security (see the migration) means PostgreSQL only shows a student their own rows.
"""

from datetime import datetime
from uuid import UUID, uuid7

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    SmallInteger,
    String,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from vidyora.core.database import Base

Moment = DateTime(timezone=True)


class StudentProfile(Base):
    __tablename__ = "student_profiles"
    __table_args__ = (
        CheckConstraint("daily_minutes BETWEEN 5 AND 960", name="daily_minutes_range"),
        CheckConstraint("study_days <@ ARRAY[1,2,3,4,5,6,7]::smallint[]", name="study_days_valid"),
    )

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )

    country_code: Mapped[str | None] = mapped_column(String(2))
    region: Mapped[str | None] = mapped_column(String(100))
    city: Mapped[str | None] = mapped_column(String(100))

    education_level: Mapped[str | None] = mapped_column(String(30))
    education_detail: Mapped[str | None] = mapped_column(String(100))
    stream: Mapped[str | None] = mapped_column(String(100))

    goal_undecided: Mapped[bool] = mapped_column(server_default=text("false"))
    goal_reason: Mapped[str | None] = mapped_column(String(300))
    goal_knowledge: Mapped[str | None] = mapped_column(String(30))

    language: Mapped[str | None] = mapped_column(String(100))
    budget: Mapped[str | None] = mapped_column(String(30))

    # Monday is 1 and Sunday is 7.
    study_days: Mapped[list[int]] = mapped_column(
        ARRAY(SmallInteger), server_default=text("'{}'::smallint[]")
    )
    daily_minutes: Mapped[int | None] = mapped_column(SmallInteger)
    study_time: Mapped[str | None] = mapped_column(String(30))

    # The onboarding question to show next. Empty once onboarding is finished.
    next_step: Mapped[str | None] = mapped_column(String(30), server_default="place")
    created_at: Mapped[datetime] = mapped_column(Moment, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        Moment, server_default=func.now(), onupdate=func.now()
    )


class CareerGoal(Base):
    """A career in the student's own words. A goal keeps its id while it stays on the list."""

    __tablename__ = "career_goals"
    __table_args__ = (
        Index("uq_career_goals_title", "user_id", text("lower(title)"), unique=True),
        Index("uq_career_goals_primary", "user_id", unique=True, postgresql_where="is_primary"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid7)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(100))
    is_primary: Mapped[bool]
    created_at: Mapped[datetime] = mapped_column(Moment, server_default=func.now())


class ProfileItem(Base):
    """One entry in a list, such as a subject, an interest or a skill."""

    __tablename__ = "profile_items"
    __table_args__ = (
        CheckConstraint(
            "kind IN ('subject', 'interest', 'skill', 'strength', 'difficulty', 'learning_style')",
            name="kind_known",
        ),
        CheckConstraint("level IS NULL OR kind = 'skill'", name="level_only_for_skills"),
        Index("uq_profile_items_label", "user_id", "kind", text("lower(label)"), unique=True),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid7)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    kind: Mapped[str] = mapped_column(String(20))
    label: Mapped[str] = mapped_column(String(100))
    level: Mapped[str | None] = mapped_column(String(20))
    position: Mapped[int] = mapped_column(SmallInteger)
