"""Shapes of the news page."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel

Topic = Literal["exams", "colleges", "science"]


class NewsOutput(BaseModel):
    title: str
    url: str
    source: str
    topic: Topic
    day: date  # in India
    for_goal: bool


class SourceOutput(BaseModel):
    name: str
    website: str
    read_at: datetime | None
    late: bool  # we have not reached it for a day, so news may be missing


class NewsPage(BaseModel):
    today: date
    goal: str | None
    items: list[NewsOutput]
    sources: list[SourceOutput]
