"""Every job on the O*NET list. American information, kept apart from careers checked for India."""

from sqlalchemy import CheckConstraint, SmallInteger, String
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from vidyora.core.database import Base


class Job(Base):
    __tablename__ = "jobs"
    __table_args__ = (CheckConstraint("education BETWEEN 2 AND 5", name="education_known"),)

    slug: Mapped[str] = mapped_column(String(100), primary_key=True)
    code: Mapped[str] = mapped_column(String(10), unique=True)  # O*NET's own number for it
    title: Mapped[str] = mapped_column(String(100), unique=True)
    field: Mapped[str] = mapped_column(String(60), index=True)
    summary: Mapped[str] = mapped_column(String(1000))
    # O*NET's "job zone": how much preparation the job usually needs in the United States.
    education: Mapped[int | None] = mapped_column(SmallInteger)
    tasks: Mapped[list[str]] = mapped_column(ARRAY(String(500)))
    other_names: Mapped[list[str]] = mapped_column(ARRAY(String(200)))
