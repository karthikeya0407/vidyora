"""Shared knowledge about careers. The same for every student; the backend can only read it."""

from datetime import date
from uuid import UUID, uuid7

from sqlalchemy import CheckConstraint, ForeignKey, SmallInteger, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship

from vidyora.core.database import Base


class Source(Base):
    """A page or document that a fact comes from."""

    __tablename__ = "sources"

    id: Mapped[str] = mapped_column(String(60), primary_key=True)
    publisher: Mapped[str] = mapped_column(String(200))
    title: Mapped[str] = mapped_column(String(200))
    url: Mapped[str] = mapped_column(String(500))
    dated: Mapped[str | None] = mapped_column(String(60))  # as the source writes it, if it does
    checked_on: Mapped[date]


class Career(Base):
    __tablename__ = "careers"

    slug: Mapped[str] = mapped_column(String(60), primary_key=True)
    title: Mapped[str] = mapped_column(String(100), unique=True)
    other_names: Mapped[list[str]] = mapped_column(ARRAY(String(100)))
    field: Mapped[str] = mapped_column(String(60))
    # General descriptions in our own words. Rules and requirements belong in career_facts.
    summary: Mapped[str] = mapped_column(String(300))
    tasks: Mapped[list[str]] = mapped_column(ARRAY(String(200)))
    not_confirmed: Mapped[list[str]] = mapped_column(ARRAY(String(300)))

    facts: Mapped[list[CareerFact]] = relationship(order_by="CareerFact.position")


class CareerFact(Base):
    __tablename__ = "career_facts"
    __table_args__ = (
        CheckConstraint(
            "status IN ('official', 'trusted', 'ai_suggestion', 'unverified')", name="status_known"
        ),
        CheckConstraint(
            "source_id IS NOT NULL OR status IN ('ai_suggestion', 'unverified')",
            name="verified_needs_source",
        ),
        UniqueConstraint("career_slug", "country_code", "position"),
        UniqueConstraint("career_slug", "key", name="uq_career_facts_key"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid7)
    career_slug: Mapped[str] = mapped_column(ForeignKey("careers.slug", ondelete="CASCADE"))
    country_code: Mapped[str] = mapped_column(String(2))
    position: Mapped[int] = mapped_column(SmallInteger)
    # Students' progress refers to this name, so never change it once a step is published.
    key: Mapped[str] = mapped_column(String(60))
    heading: Mapped[str] = mapped_column(String(100))
    detail: Mapped[str] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(20))
    source_id: Mapped[str | None] = mapped_column(ForeignKey("sources.id"))

    source: Mapped[Source | None] = relationship()
