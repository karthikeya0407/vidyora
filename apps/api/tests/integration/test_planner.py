"""The daily plan follows the student: their goal, their time, their results and their breaks."""

from collections.abc import Callable
from datetime import date, timedelta
from typing import Any
from uuid import UUID

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text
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


def add_own(client: TestClient, title: str, minutes: int, day: date) -> int:
    data = {"title": title, "minutes": minutes, "day": day.isoformat()}
    return client.post("/plan/tasks", json=data).status_code


def test_the_plan_makes_room_for_a_students_own_task(asha: TestClient) -> None:
    before = titles(plan(asha))
    assert add_own(asha, " Chemistry homework ", 30, MONDAY) == 204
    after = plan(asha)
    own = next(task for task in after["tasks"] if task["own"])
    assert (own["title"], own["minutes"], own["link"]) == ("Chemistry homework", 30, "")
    assert total(after) <= 60
    # A task that fits stays where it was.
    assert before[0] in titles(after)
    assert asha.post(f"/plan/tasks/{own['id']}/remove").status_code == 204
    again = plan(asha)
    assert "Chemistry homework" not in titles(again) and total(again) > 30
    # Only a student's own tasks can be removed.
    assert asha.post(f"/plan/tasks/{again['tasks'][0]['id']}/remove").status_code == 404


def test_a_long_own_task_leaves_no_room_for_ours(asha: TestClient) -> None:
    plan(asha)
    add_own(asha, "Project", 120, MONDAY)
    assert titles(plan(asha)) == ["Project"]


def test_own_tasks_wait_until_they_are_finished(asha: TestClient) -> None:
    friday = MONDAY + timedelta(days=4)
    add_own(asha, "Homework", 20, friday)
    assert [task["title"] for task in plan(asha)["coming"]] == ["Homework"]
    assert "Homework" in titles(plan(asha, friday))
    saturday = plan(asha, friday + timedelta(days=1))
    assert saturday["state"] == "rest" and saturday["tasks"] == []
    assert [task["day"] for task in saturday["coming"]] == ["2027-01-04"]
    monday = plan(asha, friday + timedelta(days=3))
    assert "Homework" in titles(monday) and total(monday) <= 60
    # A break moves it to the first study day afterwards.
    asha.put("/plan/break", json={"days": 3})
    away = plan(asha)
    assert away["tasks"] == [] and away["coming"][0]["day"] == "2027-01-07"
    assert add_own(asha, "Too early", 20, friday + timedelta(days=4)) == 409
    assert "Homework" in titles(plan(asha, date(2027, 1, 7)))


def test_an_own_task_shows_on_a_rest_day(asha: TestClient) -> None:
    saturday = MONDAY + timedelta(days=5)
    plan(asha, saturday)
    assert add_own(asha, "Revise", 20, saturday) == 204
    result = plan(asha)
    assert result["state"] == "rest" and titles(result) == ["Revise"]


@pytest.mark.parametrize(
    ("title", "minutes", "days", "status"),
    [("", 20, 0, 422), ("<b>", 20, 0, 422), ("A", 4, 0, 422), ("A", 241, 0, 422)]
    + [("A", 20, -1, 422), ("A", 20, 400, 422), ("A", 20, 366, 204)],
)
def test_own_tasks_are_checked(
    asha: TestClient, title: str, minutes: int, days: int, status: int
) -> None:
    assert add_own(asha, title, minutes, MONDAY + timedelta(days=days)) == status


def test_own_tasks_have_a_limit_and_an_owner(asha: TestClient, make_member: MakeMember) -> None:
    for number in range(30):
        assert add_own(asha, f"Task {number}", 5, MONDAY + timedelta(days=9)) == 204
    assert add_own(asha, "One more", 5, MONDAY) == 409
    own = add_own_id(asha)
    ravi = make_member("ravi@example.com")
    assert ravi.post(f"/plan/tasks/{own}/remove").status_code == 404
    assert plan(ravi)["coming"] == []


def add_own_id(client: TestClient) -> str:
    return str(plan(client)["coming"][0]["id"])


def set_exam(client: TestClient, day: date) -> int:
    data = {"name": "Bank exam", "day": day.isoformat()}
    return client.put("/plan/exam", json=data).status_code


def test_an_exam_date_changes_the_plan_until_it_is_over(asha: TestClient) -> None:
    exam = MONDAY + timedelta(days=2)
    assert set_exam(asha, MONDAY) == 422
    assert set_exam(asha, exam) == 204
    assert plan(asha)["exam"] == {"name": "Bank exam", "day": exam.isoformat(), "days_left": 2}
    # The day before is lighter, and a moved task skips the exam day.
    tuesday = plan(asha, MONDAY + timedelta(days=1))
    assert tuesday["lighter"] and total(tuesday) <= 40
    assert tuesday["next_day"] == "2026-12-31"
    task = tuesday["tasks"][0]
    asha.post(f"/plan/tasks/{task['id']}/move")
    today = plan(asha, exam)
    assert today["state"] == "exam" and today["tasks"] == []
    after = plan(asha, exam + timedelta(days=1))
    assert after["exam"] is None and after["state"] == "study"
    assert task["title"] in titles(after)

    assert set_exam(asha, exam + timedelta(days=100)) == 204
    assert asha.post("/plan/exam/remove").status_code == 204
    assert plan(asha)["exam"] is None


def test_a_near_exam_brings_practice_to_every_goal(asha: TestClient) -> None:
    asha.post("/careers/doctor/goal")
    assert not titles(plan(asha))[0].startswith("Practise")
    set_exam(asha, MONDAY + timedelta(days=20))
    assert any(title.startswith("Practise") for title in titles(plan(asha)))


def test_what_comes_first_is_the_students_choice(asha: TestClient) -> None:
    study_time(asha, [1, 2, 3, 4, 5], 120)
    done = plan(asha)["tasks"][0]
    asha.put(f"/plan/tasks/{done['id']}", json={"done": True})
    assert asha.put("/plan/first", json={"first": "reading"}).status_code == 204
    result = plan(asha)
    assert result["first"] == "reading" and total(result) <= 120
    assert result["tasks"][0]["id"] == done["id"]
    assert any(title.startswith("Read") for title in titles(result)[1:])
    assert asha.put("/plan/first", json={"first": "luck"}).status_code == 422
    asha.put("/plan/first", json={"first": None})
    assert plan(asha)["first"] is None


def test_the_download_has_the_exam_and_own_tasks(asha: TestClient) -> None:
    add_own(asha, "Homework", 20, MONDAY)
    set_exam(asha, MONDAY + timedelta(days=20))
    saved = asha.get("/privacy/export").json()["study_plan"]
    assert (saved["exam_name"], saved["exam_day"]) == ("Bank exam", "2027-01-17")
    assert "Homework" in [task["task"] for task in saved["tasks"]]


def project_tasks(result: Any) -> list[Any]:
    return [task for task in result["tasks"] if task["title"].startswith("Your project")]


def test_a_started_project_takes_its_turn(asha: TestClient) -> None:
    path = "/projects/shop-sales-sheet/work"
    asha.put(path, json={"steps": ["ask"]})
    monday = plan(asha)
    (task,) = project_tasks(monday)
    assert task["title"] == "Your project: A sales sheet for a small shop"
    assert task["detail"] == "Next step: Record seven days."
    assert task["link"] == "/practice/projects/shop-sales-sheet"
    assert total(monday) <= 60
    # It uses study time, so practice for the exam is still there.
    others = [one for one in monday["tasks"] if one != task]
    assert any(one["link"].startswith("/practice") for one in others)

    assert not project_tasks(plan(asha, MONDAY + timedelta(days=1)))
    assert not project_tasks(plan(asha, MONDAY + timedelta(days=2)))
    assert project_tasks(plan(asha, MONDAY + timedelta(days=3)))

    asha.put(path, json={"result": "Made it", "finished": True})
    assert not project_tasks(plan(asha, MONDAY + timedelta(days=7)))


def test_a_project_waits_for_an_exam_and_is_forgotten_after_two_weeks(
    asha: TestClient, engine: Engine
) -> None:
    asha.put("/projects/paper-bridge/work", json={"steps": ["gap"]})
    set_exam(asha, MONDAY + timedelta(days=10))
    assert not project_tasks(plan(asha))
    assert asha.post("/plan/exam/remove").status_code == 204
    with engine.begin() as connection:
        connection.execute(text("UPDATE project_works SET changed_at = now() - interval '15 days'"))
    assert not project_tasks(plan(asha, MONDAY + timedelta(days=1)))


def test_a_student_who_likes_videos_gets_them_and_they_play_here(asha: TestClient) -> None:
    asha.post("/careers/data-analyst/goal")
    asha.put("/profile/learning", json={"language": "English", "learning_styles": ["videos"]})
    videos = [task for task in plan(asha)["tasks"] if task["title"].startswith("Watch: ")]
    assert videos
    assert all(task["link"].startswith("/learn/videos/video-") for task in videos)


def test_short_videos_do_not_make_the_day_shorter(asha: TestClient) -> None:
    for number in range(5):
        today = plan(asha, MONDAY + timedelta(days=number))
        assert "Watch: What a ratio is" not in titles(today)
        finish_all(asha)
    assert total(plan(asha, MONDAY)) == 60
