"""The daily plan follows the student: their goal, their time, their results and their breaks."""

from collections.abc import Callable
from datetime import date, timedelta
from typing import Any
from uuid import UUID

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from vidyora.modules.careers.load import load_careers
from vidyora.modules.library.load import load_resources
from vidyora.modules.planner.router import get_today
from vidyora.modules.practice.questions import questions

pytestmark = pytest.mark.integration

MakeMember = Callable[[str], TestClient]
MONDAY = date(2026, 12, 28)


@pytest.fixture
def asha(make_member: MakeMember, engine: Engine) -> TestClient:
    with Session(engine) as session:
        load_careers(session)
        load_resources(session)
    client = make_member("asha@example.com")
    client.post("/careers/bank-officer/goal")
    study_time(client, [1, 2, 3, 4, 5], 60)
    be_on(client, MONDAY)
    return client


def be_on(client: TestClient, day: date) -> None:
    app = client.app
    assert isinstance(app, FastAPI)
    app.dependency_overrides[get_today] = lambda: day


def study_time(client: TestClient, days: list[int], minutes: int) -> None:
    data = {"study_days": days, "daily_minutes": minutes, "study_time": None}
    assert client.put("/profile/time", json=data).status_code == 200


def plan(client: TestClient, day: date | None = None) -> Any:
    if day:
        be_on(client, day)
    response = client.get("/plan")
    assert response.status_code == 200, response.text
    return response.json()


def titles(result: Any) -> list[str]:
    return [task["title"] for task in result["tasks"]]


def total(result: Any) -> int:
    return sum(task["minutes"] for task in result["tasks"])


def finish_all(client: TestClient) -> None:
    for task in client.get("/plan").json()["tasks"]:
        assert client.put(f"/plan/tasks/{task['id']}", json={"done": True}).status_code == 204


def take_test(client: TestClient, wrong_topic: str | None, subject: str = "maths") -> str:
    test = client.post("/practice/tests", json={"subject": subject}).json()["id"]
    for one in client.get(f"/practice/tests/{test}").json()["questions"]:
        answer = questions()[one["id"]].answer
        if one["topic"] == wrong_topic:
            answer = (answer + 1) % 4
        data = {"question": one["id"], "choice": answer}
        client.put(f"/practice/tests/{test}/answer", json=data)
    client.post(f"/practice/tests/{test}/finish")
    return str(test)


def test_a_plan_fits_the_time_and_stays_the_same(asha: TestClient) -> None:
    first = plan(asha)
    assert first["state"] == "study" and first["has_roadmap"] and not first["time_guessed"]
    assert 45 <= total(first) <= 60
    assert any(task["link"].startswith("https://") for task in first["tasks"])
    assert first["next_day"] == "2026-12-29"
    assert plan(asha)["tasks"] == first["tasks"]
    assert len({task["id"] for task in first["tasks"]}) == len(first["tasks"])


def test_finished_tasks_count_and_can_be_taken_back(asha: TestClient) -> None:
    task = plan(asha)["tasks"][0]
    asha.put(f"/plan/tasks/{task['id']}", json={"done": True})
    after = plan(asha)
    assert after["tasks"][0]["done"]
    assert after["week"][0]["done"] == task["minutes"]
    asha.put(f"/plan/tasks/{task['id']}", json={"done": False})
    assert plan(asha)["week"][0]["done"] == 0
    finish_all(asha)
    next_week = plan(asha, MONDAY + timedelta(days=7))
    assert next_week["last_week"] == total(after)


def test_unfinished_tasks_do_not_pile_up_and_days_get_lighter(asha: TestClient) -> None:
    for number in range(3):
        result = plan(asha, MONDAY + timedelta(days=number))
        assert total(result) <= 60 and not result["lighter"]
    lighter = plan(asha, MONDAY + timedelta(days=3))
    assert lighter["lighter"] and total(lighter) <= 40


def test_a_moved_task_waits_for_the_next_study_day(asha: TestClient) -> None:
    friday = MONDAY + timedelta(days=4)
    task = plan(asha, friday)["tasks"][0]
    assert asha.post(f"/plan/tasks/{task['id']}/move").status_code == 204
    assert task["title"] not in titles(plan(asha))
    # It cannot be moved from a page that still shows the old plan.
    assert asha.post(f"/plan/tasks/{task['id']}/move").status_code == 409
    assert plan(asha, friday + timedelta(days=1))["state"] == "rest"
    there = plan(asha, friday + timedelta(days=3))
    assert there["tasks"][0]["id"] == task["id"] and there["tasks"][0]["moved"]
    assert total(there) <= 60
    assert len(set(titles(there))) == len(titles(there))


def test_a_new_study_time_or_goal_changes_what_is_not_finished(asha: TestClient) -> None:
    task = plan(asha)["tasks"][0]
    asha.put(f"/plan/tasks/{task['id']}", json={"done": True})
    study_time(asha, [1, 2], 120)
    longer = plan(asha)
    assert longer["tasks"][0]["id"] == task["id"]
    assert 60 < total(longer) <= 120
    asha.post("/careers/doctor/goal")
    doctor = plan(asha)
    assert doctor["tasks"][0]["id"] == task["id"]
    # Nobody asked a future doctor to practise for the bank exam.
    assert not any("Short test" in title or "Write:" in title for title in titles(doctor)[1:])


def test_rest_days_and_breaks(asha: TestClient) -> None:
    saturday = MONDAY + timedelta(days=5)
    assert plan(asha, saturday)["state"] == "rest"
    asha.post("/plan/start")
    assert plan(asha)["state"] == "study" and plan(asha)["tasks"]

    assert plan(asha, MONDAY)["tasks"]
    assert asha.put("/plan/break", json={"days": 3}).status_code == 204
    away = plan(asha)
    assert (away["state"], away["tasks"], away["back_on"]) == ("break", [], "2026-12-31")
    assert away["next_day"] == "2026-12-31"
    assert [day["study"] for day in away["week"]] == [False] * 3 + [True] * 2 + [False] * 2
    assert asha.post("/plan/start").status_code == 409
    assert asha.put("/plan/break", json={"days": None}).status_code == 204
    assert plan(asha)["tasks"]
    asha.put("/plan/break", json={"days": 3})
    assert plan(asha, MONDAY + timedelta(days=3))["state"] == "study"
    assert asha.put("/plan/break", json={"days": 15}).status_code == 422
    # Days before the break keep what they were.
    asha.put("/plan/break", json={"days": 1})
    assert [day["study"] for day in plan(asha)["week"]] == [True] * 3 + [False, True] + [False] * 2


def test_a_weak_topic_is_studied_and_then_tested(asha: TestClient) -> None:
    topic = "Percentages"
    names = {one.topic for one in questions().values()}
    assert topic in names
    for _ in range(3):
        test = take_test(asha, topic)
    today = plan(asha)
    task = next(one for one in today["tasks"] if one["title"] == f"Go over again: {topic}")
    assert task["link"] == f"/practice/{test}"
    asha.put(f"/plan/tasks/{task['id']}", json={"done": True})
    tomorrow = plan(asha, MONDAY + timedelta(days=1))
    retest = next(one for one in tomorrow["tasks"] if one["title"] == "Short test: Maths")
    assert topic in retest["detail"]
    # Not finished, but tested again anyway: the topic is still weak, so it comes back.
    take_test(asha, topic)
    assert f"Go over again: {topic}" in titles(plan(asha, MONDAY + timedelta(days=2)))


def test_a_full_exam_comes_once_a_week_when_there_is_time(asha: TestClient) -> None:
    study_time(asha, [1, 2, 3, 4, 5], 120)
    for _ in range(3):
        take_test(asha, None)
    assert any("Full-length exam" in title for title in titles(plan(asha)))
    assert total(plan(asha)) <= 120
    later = plan(asha, MONDAY + timedelta(days=1))
    assert not any("Full-length exam" in title for title in titles(later))


def test_a_student_without_a_goal_or_a_study_time_still_gets_a_plan(
    asha: TestClient, make_member: MakeMember
) -> None:
    ravi = make_member("ravi@example.com")
    result = plan(ravi)
    assert result["time_guessed"] and not result["has_roadmap"]
    assert titles(result) == ["Look at two careers"]


def test_students_cannot_touch_each_others_plan(asha: TestClient, make_member: MakeMember) -> None:
    task = UUID(plan(asha)["tasks"][0]["id"])
    ravi = make_member("ravi@example.com")
    assert ravi.put(f"/plan/tasks/{task}", json={"done": True}).status_code == 404
    assert ravi.post(f"/plan/tasks/{task}/move").status_code == 404
    assert not plan(asha)["tasks"][0]["done"]


def test_deleting_a_pdf_removes_it_from_the_plan(asha: TestClient) -> None:
    shelf = asha.post(
        "/pdfs", content=b"%PDF-1.7\nx\n%%EOF", headers={"x-file-name": "Secret%20notes.pdf"}
    )
    assert shelf.status_code == 201, shelf.text
    study_time(asha, [1], 120)
    assert "Read on: Secret notes" in titles(plan(asha))
    pdf = shelf.json()["id"]
    assert asha.post(f"/pdfs/{pdf}/delete").status_code == 204
    assert "Read on: Secret notes" not in titles(plan(asha))


def test_the_date_follows_the_time_zone_and_ignores_nonsense() -> None:
    for zone in ("Pacific%2FKiritimati", "America/New_York"):
        assert abs((get_today(zone) - get_today(None)).days) <= 1
    for nonsense in ("../../etc/passwd", "America", "x" * 500, "", "a\x00b"):
        assert get_today(nonsense) == get_today(None)


def test_the_download_has_the_plan(asha: TestClient) -> None:
    task = plan(asha)["tasks"][0]
    asha.put(f"/plan/tasks/{task['id']}", json={"done": True})
    saved = asha.get("/privacy/export").json()["study_plan"]
    assert saved["tasks"][0]["task"] == task["title"]
    assert saved["tasks"][0]["finished_at"] and saved["days"][0]["study_minutes"] == 60
