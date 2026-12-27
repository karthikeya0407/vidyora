"""News titles with links, and when we last visited each official website."""

from datetime import datetime

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from vidyora.core.database import Base


class NewsItem(Base):
    __tablename__ = "news_items"

    url: Mapped[str] = mapped_column(String(500), primary_key=True)
    source: Mapped[str] = mapped_column(String(20))
    title: Mapped[str] = mapped_column(String(400))
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class NewsVisit(Base):
    __tablename__ = "news_visits"

    source: Mapped[str] = mapped_column(String(20), primary_key=True)
    tried_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # the last success
