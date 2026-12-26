"""What a student has done on the way to a career.

The steps themselves are shared knowledge (career_facts). Progress is kept per career, so it is
still there if the student changes goal and later comes back.
"""

from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from vidyora.core.database import Base


class StepProgress(Base):
    __tablename__ = "step_progress"
    __table_args__ = (CheckConstraint("status IN ('done', 'not_for_me')", name="status_known"),)

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    # Not linked to the career tables, so correcting a career never deletes a student's progress.
    career_slug: Mapped[str] = mapped_column(String(60), primary_key=True)
    step_key: Mapped[str] = mapped_column(String(60), primary_key=True)
    status: Mapped[str] = mapped_column(String(20))
    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
