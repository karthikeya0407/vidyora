"""A student's permission to use the AI, and their chats with it.

Row-level security (see the migrations) means PostgreSQL only shows a student their own rows.
"""

from datetime import datetime
from uuid import UUID, uuid7

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text, false, func
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship

from vidyora.core.database import Base
from vidyora.modules.pdfs.models import Pdf

Moment = DateTime(timezone=True)


class AIPermission(Base):
    __tablename__ = "ai_permissions"

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    # Permission is for one company. If VIDYORA changes company, we must ask again.
    company: Mapped[str] = mapped_column(String(60))
    agreed_at: Mapped[datetime] = mapped_column(Moment, server_default=func.now())
    # Showing pages of a PDF, and then photos, came later. Students agree to each separately.
    pdf_pages_agreed_at: Mapped[datetime | None] = mapped_column(Moment)
    photos_agreed_at: Mapped[datetime | None] = mapped_column(Moment)


class ChatSettings(Base):
    __tablename__ = "chat_settings"

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    # The way of explaining chosen last. Empty means that the AI chooses.
    way: Mapped[str | None] = mapped_column(String(20))
    # Off until the student turns it on, because the first permission did not mention it.
    share_results: Mapped[bool] = mapped_column(Boolean, server_default=false())
    # Written by the student. The AI cannot add to them.
    notes: Mapped[list[str]] = mapped_column(ARRAY(String(200)), server_default="{}")


class Chat(Base):
    __tablename__ = "chats"
    __table_args__ = (Index("ix_chats_user_id_updated_at", "user_id", "updated_at"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid7)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(Moment, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(Moment, server_default=func.now())

    turns: Mapped[list[ChatTurn]] = relationship(
        order_by=lambda: (ChatTurn.created_at, ChatTurn.id), passive_deletes=True
    )


class ChatTurn(Base):
    """One question and its answer. They are saved together, so neither is ever alone."""

    __tablename__ = "chat_turns"
    __table_args__ = (Index("ix_chat_turns_chat_id_created_at", "chat_id", "created_at"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid7)
    chat_id: Mapped[UUID] = mapped_column(ForeignKey("chats.id", ondelete="CASCADE"))
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    question: Mapped[str] = mapped_column(Text)
    answer: Mapped[str] = mapped_column(Text)
    # Official facts the answer is about, such as "doctor/neet". We show those ourselves,
    # word for word.
    facts: Mapped[list[str]] = mapped_column(ARRAY(String(121)))
    # A practice answer was not written by an AI.
    practice: Mapped[bool] = mapped_column(Boolean)
    # False if the AI ran out of room.
    finished: Mapped[bool] = mapped_column(Boolean)
    # True if the student stopped it, so only the first part is here.
    stopped: Mapped[bool] = mapped_column(Boolean, server_default=false())
    # The student's own rating, if they gave one.
    helpful: Mapped[bool | None] = mapped_column(Boolean)
    created_at: Mapped[datetime] = mapped_column(Moment, server_default=func.now())

    pages: Mapped[list[ChatPage]] = relationship(
        order_by=lambda: ChatPage.page, lazy="selectin", passive_deletes=True
    )


class ChatPage(Base):
    """A picture that came with a question: a page of a PDF, or a photo if there is no PDF.

    It goes when the chat or the PDF does.
    """

    __tablename__ = "chat_pages"
    __table_args__ = (Index("ix_chat_pages_pdf_id", "pdf_id"),)

    turn_id: Mapped[UUID] = mapped_column(
        ForeignKey("chat_turns.id", ondelete="CASCADE"), primary_key=True
    )
    page: Mapped[int] = mapped_column(Integer, primary_key=True)  # photos count from 1
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    pdf_id: Mapped[UUID | None] = mapped_column(ForeignKey("pdfs.id", ondelete="CASCADE"))
    # Large, so it is only read when the AI needs it.
    picture: Mapped[bytes] = mapped_column(deferred=True)

    pdf: Mapped[Pdf | None] = relationship(lazy="joined")
