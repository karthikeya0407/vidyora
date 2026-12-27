"""The worker saves news, survives broken websites, and never visits too often."""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from vidyora.modules.careers.load import load_careers
from vidyora.modules.news.models import NewsItem
from vidyora.modules.news.sources import Source
from vidyora.modules.news.worker import visit

pytestmark = pytest.mark.integration

NOW = datetime.now(UTC)


def board(*titles: str, age: int = 1) -> str:
    when = NOW - timedelta(days=age)
    return "".join(
        f"<content>{title}</content>"
        f'<a href="/Download/Notice/Notice_{when + timedelta(seconds=place):%Y%m%d%H%M%S}.pdf">'
        for place, title in enumerate(titles)
    )


def only_nta(page: str) -> Callable[[Source], str]:
    def get(source: Source) -> str:
        if source.id != "nta":
            raise TimeoutError
        return page

    return get


def titles(engine: Engine) -> set[str]:
    with Session(engine) as session:
        return set(session.scalars(select(NewsItem.title)))


def test_news_is_kept_when_a_website_breaks_and_goes_when_taken_down(engine: Engine) -> None:
    visit(engine, NOW, only_nta(board("NEET (UG) dates", "JEE (Main) city")))
    assert titles(engine) == {"NEET (UG) dates", "JEE (Main) city"}

    def too_soon(_: Source) -> str:
        pytest.fail("visited twice within three hours")

    visit(engine, NOW + timedelta(hours=2), too_soon)

    visit(engine, NOW + timedelta(hours=4), only_nta("<html>We are down</html>"))
    assert len(titles(engine)) == 2

    visit(engine, NOW + timedelta(hours=8), only_nta(board("NEET (UG) dates")))
    assert titles(engine) == {"NEET (UG) dates"}

    visit(engine, NOW + timedelta(hours=12), only_nta(board("Very old", age=90)))
    assert titles(engine) == set()


def test_a_student_sees_news_and_when_we_last_looked(
    make_member: Callable[[str], TestClient],
    new_client: Callable[[], TestClient],
    engine: Engine,
) -> None:
    with Session(engine) as session:
        load_careers(session)
    asha = make_member("asha@example.com")
    assert asha.post("/careers/doctor/goal").status_code < 300
    visit(engine, NOW, only_nta(board("NEET (UG) dates", "JEE (Main) city")))

    page = asha.get("/news").json()
    assert page["goal"] == "Doctor"
    assert {one["title"]: one["for_goal"] for one in page["items"]} == {
        "NEET (UG) dates": True,
        "JEE (Main) city": False,
    }
    late = {one["name"]: one["late"] for one in page["sources"]}
    assert late == {
        "National Testing Agency": False,
        "AICTE, technical education": True,
        "NASA": True,
    }
    assert new_client().get("/news").status_code == 401
