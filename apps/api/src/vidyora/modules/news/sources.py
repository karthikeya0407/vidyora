"""The official websites we read, and how to find the news on each.

We keep only a title, a date and a link. Before adding a website, read its copying rules: DD News,
for example, does not allow copying without permission, so it is not here.
"""

import html
import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree
from xml.parsers import expat

from vidyora.modules.news.schemas import Topic

INDIA = timezone(timedelta(hours=5, minutes=30))
NTA_FILE = re.compile(r"/Notice_(\d{14})\.pdf$")
# Government titles often end in "-reg.", short for "regarding".
OFFICE_ENDING = re.compile(r"[\s\-–—(.]+reg\b[\s.)]*$", re.IGNORECASE)


@dataclass(frozen=True)
class Found:
    title: str
    url: str
    published_at: datetime


@dataclass(frozen=True)
class Source:
    id: str
    name: str
    topic: Topic
    website: str  # for students
    address: str  # for our worker
    hosts: frozenset[str]  # links to any other website are left out
    read: Callable[[str], list[Found]]
    # True if the page lists everything, so a notice that has gone was taken down.
    complete: bool = False
    skip: re.Pattern[str] | None = None


def tidy(title: str) -> str:
    return OFFICE_ENDING.sub("", " ".join(html.unescape(title).split()))


class _NoticeBoard(HTMLParser):
    """NTA puts each title in a <content> tag, followed by a link to the notice."""

    def __init__(self) -> None:
        super().__init__()
        self.found: list[Found] = []
        self._title = ""
        self._reading = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "content":
            self._title, self._reading = "", True
        elif tag == "a" and self._title:
            link = dict(attrs).get("href") or ""
            if match := NTA_FILE.search(link):
                try:
                    when = datetime.strptime(match[1], "%Y%m%d%H%M%S").replace(tzinfo=INDIA)
                except ValueError:
                    return
                self.found.append(Found(self._title, urljoin("https://nta.ac.in/", link), when))
                self._title = ""

    def handle_endtag(self, tag: str) -> None:
        if tag == "content":
            self._reading = False

    def handle_data(self, data: str) -> None:
        if self._reading:
            self._title += data


def read_notice_board(page: str) -> list[Found]:
    board = _NoticeBoard()
    board.feed(page)
    return board.found


def _refuse(*_: object) -> None:
    """A feed never needs its own XML rules, and they are how harmful XML attacks its reader."""
    raise ValueError("unexpected XML")


def read_feed(page: str) -> list[Found]:
    page = page.strip()
    check = expat.ParserCreate()
    check.StartDoctypeDeclHandler = _refuse
    check.Parse(page, True)
    found = []
    for item in ElementTree.fromstring(page).iter("item"):  # noqa: S314 (checked above)
        title, link, day = (item.findtext(name) or "" for name in ("title", "link", "pubDate"))
        try:
            when = parsedate_to_datetime(day.strip())
        except ValueError:
            continue
        found.append(Found(title, link.strip(), when if when.tzinfo else when.replace(tzinfo=UTC)))
    return found


def read_page(source: Source, page: str) -> list[Found]:
    """The usable news, newest first, each title once."""
    chosen: dict[str, Found] = {}
    for one in sorted(source.read(page), key=lambda one: one.published_at, reverse=True):
        title, link = tidy(one.title), urlsplit(one.url)
        if (
            title
            and len(title) <= 400
            and len(one.url) <= 500
            and link.scheme == "https"
            and link.hostname in source.hosts
            and not (source.skip and source.skip.search(title))
        ):
            chosen.setdefault(title, Found(title, one.url, one.published_at))
    return list(chosen.values())


SOURCES = (
    Source(
        id="nta",
        name="National Testing Agency",
        topic="exams",
        website="https://nta.ac.in/NoticeBoardArchive",
        address="https://nta.ac.in/NoticeBoardArchive",
        hosts=frozenset({"nta.ac.in"}),
        read=read_notice_board,
        complete=True,
        # Notices that look for exam staff or companies, not students.
        skip=re.compile(r"empanelment|\btenders?\b", re.IGNORECASE),
    ),
    Source(
        id="aicte",
        name="AICTE, technical education",
        topic="colleges",
        website="https://www.aicte.gov.in/",
        address="https://www.aicte.gov.in/rss.xml",
        hosts=frozenset({"www.aicte.gov.in"}),
        read=read_feed,
    ),
    Source(
        id="nasa",
        name="NASA",
        topic="science",
        website="https://www.nasa.gov/news/",
        address="https://www.nasa.gov/feed/",
        hosts=frozenset({"www.nasa.gov", "science.nasa.gov"}),
        read=read_feed,
        skip=re.compile(r"^APOD"),  # a picture a day, often by private photographers
    ),
)
