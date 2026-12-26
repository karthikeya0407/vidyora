"""PDFs a student has uploaded, where they stopped reading, and their notes.

Row-level security (see the migrations) means PostgreSQL only shows a student their own rows.
"""

from datetime import datetime
from uuid import UUID, uuid7

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from vidyora.core.database import Base

Moment = DateTime(timezone=True)


class Pdf(Base):
    __tablename__ = "pdfs"
    __table_args__ = (
        Index("ix_pdfs_user_id_opened_at", "user_id", "opened_at"),
        CheckConstraint("page >= 1 AND page <= coalesce(pages, 1)", name="page_exists"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid7)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(150))
    size: Mapped[int] = mapped_column(Integer)
    page: Mapped[int] = mapped_column(Integer, default=1)
    # Known only after the student's own browser has opened the PDF.
    pages: Mapped[int | None] = mapped_column(Integer)
    added_at: Mapped[datetime] = mapped_column(Moment, server_default=func.now())
    opened_at: Mapped[datetime] = mapped_column(Moment, server_default=func.now())

    notes: Mapped[list[PdfNote]] = relationship(
        order_by=lambda: (PdfNote.page, PdfNote.id), passive_deletes=True
    )


class PdfFile(Base):
    """The file itself, kept apart so that listing PDFs never reads whole files."""

    __tablename__ = "pdf_files"

    pdf_id: Mapped[UUID] = mapped_column(
        ForeignKey("pdfs.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    content: Mapped[bytes]


class PdfNote(Base):
    __tablename__ = "pdf_notes"
    __table_args__ = (Index("ix_pdf_notes_pdf_id_page", "pdf_id", "page"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid7)
    pdf_id: Mapped[UUID] = mapped_column(ForeignKey("pdfs.id", ondelete="CASCADE"))
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    page: Mapped[int] = mapped_column(Integer)
    text: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(Moment, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        Moment, server_default=func.now(), onupdate=func.now()
    )
