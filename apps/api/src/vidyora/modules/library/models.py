"""Free study resources, and the ones each student has saved."""

from datetime import date, datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, SmallInteger, String, func
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from vidyora.core.database import Base


class Resource(Base):
    """Shared by everyone; the backend can only read it. We link to these, never copy them."""

    __tablename__ = "resources"
    __table_args__ = (
        CheckConstraint(
            "kind IN ('textbook', 'course', 'practice', 'syllabus', 'lab', 'guide', 'video')",
            name="kind_known",
        ),
        CheckConstraint("url LIKE 'https://%'", name="url_secure"),
    )

    id: Mapped[str] = mapped_column(String(60), primary_key=True)
    position: Mapped[int] = mapped_column(SmallInteger)
    title: Mapped[str] = mapped_column(String(150))
    publisher: Mapped[str] = mapped_column(String(200))
    url: Mapped[str] = mapped_column(String(500))
    kind: Mapped[str] = mapped_column(String(20))
    about: Mapped[str] = mapped_column(String(300))
    subjects: Mapped[list[str]] = mapped_column(ARRAY(String(60)))
    note: Mapped[str | None] = mapped_column(String(300))
    checked_on: Mapped[date]
    # Steps this helps with, such as "doctor/neet". Loading checks that each one exists.
    steps: Mapped[list[str]] = mapped_column(ARRAY(String(121)))


class SavedResource(Base):
    """Row-level security means PostgreSQL only shows a student their own rows."""

    __tablename__ = "saved_resources"

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    resource_id: Mapped[str] = mapped_column(
        ForeignKey("resources.id", ondelete="CASCADE"), primary_key=True
    )
    saved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
