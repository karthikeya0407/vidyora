"""Saves what the worker found and chooses what a student sees."""

import re
from datetime import datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from vidyora.modules.exam_calendar.service import all_exams
from vidyora.modules.news.models import NewsItem, NewsVisit
from vidyora.modules.news.schemas import NewsOutput, SourceOutput
from vidyora.modules.news.sources import INDIA, SOURCES, Found, Source

KEEP = timedelta(days=60)
EVERY = timedelta(hours=3)
LATE = timedelta(days=1)

# Words in a title, and the exams in our calendar they are about.
EXAM_WORDS = {
    r"\bJEE\b": ("jee-main-1", "jee-main-2"),
    r"\bNEET\b": ("neet-ug",),
    r"\bUGC[\s-]*NET\b": ("ugc-net",),
    r"\bCUET\W*PG\b": ("cuet-pg",),
    r"\bCMAT\b": ("cmat",),
    r"\bNCHM\b": ("nchm-jee",),
    r"\bNIFT": ("niftee",),
}


def careers_for(title: str) -> set[str]:
    exams = {one.id: one.careers for one in all_exams()}
    return {
        career
        for words, ids in EXAM_WORDS.items()
        # The hotel exam is called NCHM JEE, but it is not the engineering exam.
        if re.search(words, title.replace("NCHM JEE", "NCHM"))
        for one in ids
        for career in exams[one]
    }


def is_due(session: Session, source: Source, now: datetime) -> bool:
    visit = session.get(NewsVisit, source.id)
    return visit is None or visit.tried_at <= now - EVERY


def note_visit(session: Session, source: Source, now: datetime, *, worked: bool) -> None:
    visit = session.get(NewsVisit, source.id) or NewsVisit(source=source.id)
    visit.tried_at = now
    if worked:
        visit.read_at = now
    session.add(visit)


def save(session: Session, source: Source, found: list[Found], now: datetime) -> None:
    fresh = [one for one in found if now - KEEP <= one.published_at <= now + timedelta(days=1)]
    if fresh:
        rows = insert(NewsItem).values(
            [
                {
                    "url": one.url,
                    "source": source.id,
                    "title": one.title,
                    "published_at": one.published_at,
                }
                for one in {one.url: one for one in fresh}.values()
            ]
        )
        session.execute(
            rows.on_conflict_do_update(
                index_elements=[NewsItem.url],
                set_={"title": rows.excluded.title, "published_at": rows.excluded.published_at},
            )
        )
    mine = delete(NewsItem).where(NewsItem.source == source.id)
    session.execute(mine.where(NewsItem.published_at < now - KEEP))
    if source.complete:
        session.execute(mine.where(NewsItem.url.not_in([one.url for one in fresh])))


def listed(session: Session, career: str | None, now: datetime) -> list[NewsOutput]:
    known = {one.id: one for one in SOURCES}
    rows = session.scalars(
        select(NewsItem)
        .where(NewsItem.source.in_(known), NewsItem.published_at >= now - KEEP)
        .order_by(NewsItem.published_at.desc(), NewsItem.url)
        .limit(300)
    )
    return [
        NewsOutput(
            title=one.title,
            url=one.url,
            source=known[one.source].name,
            topic=known[one.source].topic,
            day=one.published_at.astimezone(INDIA).date(),
            for_goal=career is not None and career in careers_for(one.title),
        )
        for one in rows
    ]


def sources(session: Session, now: datetime) -> list[SourceOutput]:
    visits = {one.source: one.read_at for one in session.scalars(select(NewsVisit))}
    return [
        SourceOutput(
            name=one.name,
            website=one.website,
            read_at=(read_at := visits.get(one.id)),
            late=read_at is None or read_at < now - LATE,
        )
        for one in SOURCES
    ]
