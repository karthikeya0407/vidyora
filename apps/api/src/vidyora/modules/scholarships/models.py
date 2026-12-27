"""The scholarships each student saved.

Some are only for one community, so a saved one can say something private about a student. Never
use these rows for anything except showing them to that student.
"""

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from vidyora.core.database import Base


class SavedScholarship(Base):
    """Row-level security means PostgreSQL only shows a student their own rows."""

    __tablename__ = "saved_scholarships"

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    # Its id in scholarships.json. One that leaves the file is simply not shown any more.
    scholarship_id: Mapped[str] = mapped_column(String(60), primary_key=True)
    saved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
