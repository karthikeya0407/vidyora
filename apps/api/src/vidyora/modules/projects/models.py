"""What each student did in a project. The projects themselves are in projects.json."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from vidyora.core.database import Base


class ProjectWork(Base):
    """Row-level security means PostgreSQL only shows a student their own rows."""

    __tablename__ = "project_works"

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    # Its id in projects.json. Work on one that leaves the file is kept, but not shown.
    project_id: Mapped[str] = mapped_column(String(60), primary_key=True)
    steps: Mapped[list[str]] = mapped_column(ARRAY(String(60)))
    result: Mapped[str] = mapped_column(String(600))
    link: Mapped[str] = mapped_column(String(120))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
