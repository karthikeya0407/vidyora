"""The calendar knows the student's goal and the exam in their plan, and nobody else's."""

from collections.abc import Callable
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from vidyora.modules.careers.load import load_careers
from vidyora.modules.planner.router import get_today

pytestmark = pytest.mark.integration


def test_the_calendar_follows_the_student(
    make_member: Callable[[str], TestClient],
    new_client: Callable[[], TestClient],
    engine: Engine,
) -> None:
    with Session(engine) as session:
        load_careers(session)
    asha, ravi = make_member("asha@example.com"), make_member("ravi@example.com")
    empty = asha.get("/exam-calendar").json()
    assert (empty["goal"], empty["career"], empty["planned"]) == (None, None, None)
    assert len(empty["exams"]) == 36

    exam = {"name": "NEET", "day": (get_today() + timedelta(days=30)).isoformat()}
    assert asha.post("/careers/doctor/goal").status_code < 300
    assert asha.put("/plan/exam", json=exam).status_code == 204
    found = asha.get("/exam-calendar").json()
    assert (found["goal"], found["career"], found["planned"]) == ("Doctor", "doctor", exam)
    assert ravi.get("/exam-calendar").json()["planned"] is None

    assert new_client().get("/exam-calendar").status_code == 401
