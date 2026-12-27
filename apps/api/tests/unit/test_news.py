"""Only safe, official titles come out of a page, and they are matched with the right goals."""

import gzip
from datetime import UTC, datetime
from urllib.parse import urlsplit

import pytest

from vidyora.modules.exam_calendar.service import all_exams
from vidyora.modules.news.service import EXAM_WORDS, careers_for
from vidyora.modules.news.sources import SOURCES, read_page, tidy
from vidyora.modules.news.worker import LARGEST, unpack

NTA, AICTE, NASA = SOURCES


def notice(title: str, link: str) -> str:
    return f'<tr><td><content style="x">{title}&nbsp;</content></td><td><a href="{link}">Read</a>'


def feed(*items: tuple[str, str, str]) -> str:
    rows = "".join(
        f"<item><title>{title}</title><link>{link}</link><pubDate>{day}</pubDate></item>"
        for title, link, day in items
    )
    return f'<?xml version="1.0"?><rss><channel>{rows}</channel></rss>'


DAY = "Thu, 24 Dec 2026 10:00:00 +0000"


def test_the_notice_board_gives_titles_links_and_indian_times() -> None:
    page = (
        notice(
            "Answer Keys of UGC-NET &amp; more -reg.", "/Download/Notice/Notice_20261227003000.pdf"
        )
        + notice("No time in the name", "/Download/Notice/Other.pdf")
        + notice("Impossible date", "/Download/Notice/Notice_20269999999999.pdf")
    )
    (one,) = read_page(NTA, page)
    assert one.title == "Answer Keys of UGC-NET & more"
    assert one.url == "https://nta.ac.in/Download/Notice/Notice_20261227003000.pdf"
    assert one.published_at == datetime(2026, 12, 26, 19, 0, tzinfo=UTC)


def test_a_feed_gives_each_title_once_and_only_links_to_its_own_website() -> None:
    page = feed(
        ("Quiz for students", "https://www.aicte.gov.in/node/1", DAY),
        ("Quiz for students", "https://www.aicte.gov.in/node/2", DAY),
        ("Script", "javascript:alert(1)", DAY),
        ("Elsewhere", "https://example.com/", DAY),
        ("Not safe", "http://www.aicte.gov.in/node/3", DAY),
        ("No day", "https://www.aicte.gov.in/node/4", "soon"),
    )
    assert [one.title for one in read_page(AICTE, page)] == ["Quiz for students"]


def test_the_picture_of_the_day_is_left_out() -> None:
    link = "https://science.nasa.gov/a/"
    page = feed(("APOD: 2026 December 27", link, DAY), ("Rover news", link + "b/", DAY))
    assert [one.title for one in read_page(NASA, page)] == ["Rover news"]


def test_a_feed_with_xml_tricks_is_refused() -> None:
    with pytest.raises(ValueError, match="unexpected"):
        read_page(AICTE, '<!DOCTYPE a [<!ENTITY b "c">]>' + feed())


def test_web_page_code_inside_a_feed_is_only_text() -> None:
    page = feed(("<![CDATA[Rover <!DOCTYPE html> news]]>", "https://www.nasa.gov/a/", DAY))
    assert [one.title for one in read_page(NASA, page)] == ["Rover <!DOCTYPE html> news"]


def test_notices_for_exam_staff_are_left_out() -> None:
    link = "/Download/Notice/Notice_20261227003000.pdf"
    page = notice("Online Applications for Empanelment of Invigilators", link)
    assert read_page(NTA, page + notice("Admit cards", link)) != []
    assert read_page(NTA, page) == []


def test_only_the_office_ending_is_cut() -> None:
    assert tidy("Dates – reg") == "Dates"
    assert tidy("Dates (reg.)") == "Dates"
    assert tidy("SHRESHTA 2027.reg.") == "SHRESHTA 2027"
    assert tidy("How to reg") == "How to"
    assert tidy("Register now") == "Register now"


def test_titles_are_matched_with_goals() -> None:
    assert "doctor" in careers_for("Result of NEET (UG) 2027")
    assert "civil-engineer" in careers_for("JEE (Main) 2027 Session 1")
    assert careers_for("NCHM JEE 2027") == {"hotel-manager"}
    assert careers_for("SWAYAM July 2026") == set()
    assert {one for ids in EXAM_WORDS.values() for one in ids} <= {one.id for one in all_exams()}


def test_a_page_can_arrive_compressed_but_never_too_large() -> None:
    assert unpack("<p>परीक्षा</p>".encode()) == "<p>परीक्षा</p>"
    assert unpack(gzip.compress(b"<p>Exam</p>")) == "<p>Exam</p>"
    for body in (b"a" * (LARGEST + 1), gzip.compress(b"a" * (LARGEST + 1))):
        with pytest.raises(ValueError, match="too large"):
            unpack(body)


def test_every_source_is_official_and_encrypted() -> None:
    for one in SOURCES:
        assert urlsplit(one.address).scheme == "https"
        assert urlsplit(one.address).hostname in one.hosts
        assert all(host.endswith((".gov.in", ".ac.in", ".gov")) for host in one.hosts)
