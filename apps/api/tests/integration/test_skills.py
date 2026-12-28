"""The Skill Passport shows only what the student's own work proves."""

from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from vidyora.modules.careers.load import load_careers
from vidyora.modules.practice.questions import questions

pytestmark = pytest.mark.integration

MakeMember = Callable[[str], TestClient]


@pytest.fixture
def asha(make_member: MakeMember, engine: Engine) -> TestClient:
    with Session(engine) as session:
        load_careers(session)
    return make_member("asha@example.com")


def take(client: TestClient, subject: str, right: int) -> str:
    """Finishes a test with this many right answers. The other questions stay empty."""
    test = client.post("/practice/tests", json={"subject": subject}).json()["id"]
    for one in client.get(f"/practice/tests/{test}").json()["questions"][:right]:
        body = {"question": one["id"], "choice": questions()[one["id"]].answer}
        assert client.put(f"/practice/tests/{test}/answer", json=body).status_code == 204
    assert client.post(f"/practice/tests/{test}/finish").status_code == 204
    return str(test)


def passport(client: TestClient) -> Any:
    answer = client.get("/skills")
    assert answer.status_code == 200, answer.text
    return answer.json()


def skill(client: TestClient, name: str) -> Any:
    return next(one for one in passport(client)["skills"] if one["id"] == name)


def test_a_new_student_has_no_levels(
    asha: TestClient, new_client: Callable[[], TestClient]
) -> None:
    found = passport(asha)
    assert len(found["skills"]) == 4
    assert all(one["level"] is None and one["still_needed"] == 20 for one in found["skills"])
    assert (found["writing"], found["careers"], found["told_us"]) == ([], [], [])
    assert found["projects"] == []
    assert new_client().get("/skills").status_code == 401


def test_a_level_comes_from_answers_and_follows_the_last_tests(asha: TestClient) -> None:
    first = take(asha, "maths", 3)
    maths = skill(asha, "maths")
    assert (maths["level"], maths["still_needed"], maths["right"]) == (None, 10, 3)
    take(asha, "maths", 5)
    assert skill(asha, "maths")["level"] == "starting"
    assert skill(asha, "english")["level"] is None

    for _ in range(5):
        last = take(asha, "maths", 10)
    maths = skill(asha, "maths")
    assert (maths["level"], maths["right"], maths["asked"]) == ("strong", 50, 50)
    assert [one["test"] for one in maths["results"]][0] == last
    assert len(maths["results"]) == 5
    assert (maths["first"]["test"], maths["first"]["right"]) == (first, 3)
    assert maths["next"] == {"title": "Take a short test", "link": "/practice#maths"}


def test_an_open_test_proves_nothing_yet(asha: TestClient) -> None:
    asha.post("/practice/tests", json={"subject": "maths"})
    assert skill(asha, "maths")["results"] == []


def test_a_weak_topic_is_the_next_step(asha: TestClient) -> None:
    for _ in range(3):
        last = take(asha, "maths", 0)
    step = skill(asha, "maths")["next"]
    assert step["title"].startswith("Go over again: ")
    assert step["link"] == f"/practice/{last}"


def test_an_exam_counts_for_each_of_its_subjects(asha: TestClient) -> None:
    assert asha.post("/careers/bank-officer/goal").status_code < 300
    take(asha, "ibps-officer", 0)
    found = passport(asha)
    tested = [one for one in found["skills"] if one["exam"] == "Bank officer, first exam"]
    assert found["skills"][: len(tested)] == tested
    assert {one["id"] for one in tested} == {"english", "maths", "reasoning"}
    assert all(one["results"][0]["asked"] == one["asked"] >= 30 for one in tested)
    assert [one["id"] for one in found["writing"] if one["for_goal"]] == ["essay", "reading"]


def test_writing_steps_and_own_words_are_kept_apart(
    asha: TestClient, make_member: MakeMember
) -> None:
    task = asha.get("/assignments").json()["kinds"][0]["tasks"][0]
    draft = {"text": "one two three", "checks": []}
    assert asha.put(f"/assignments/tasks/{task['id']}/draft", json=draft).status_code == 204
    assert passport(asha)["writing"] == []  # a draft is not finished work
    piece = asha.post(f"/assignments/tasks/{task['id']}/hand-in", json=draft).json()["id"]
    steps = "/roadmap/doctor/steps"
    assert asha.put(f"{steps}/subjects", json={"status": "done"}).status_code == 200
    assert asha.put(f"{steps}/age", json={"status": "not_for_me"}).status_code == 200
    told = {
        "skills": [{"label": "Excel", "level": "confident"}],
        "strengths": [],
        "difficulties": [],
    }
    assert asha.put("/profile/skills", json=told).status_code == 200

    found = passport(asha)
    assert [(one["title"], one["words"]) for one in found["writing"][0]["pieces"]] == [
        (task["title"], 3)
    ]
    assert [(one["title"], len(one["steps"])) for one in found["careers"]] == [("Doctor", 1)]
    assert found["told_us"] == [{"label": "Excel", "level": "confident"}]
    assert all(one["level"] is None for one in found["skills"])

    ravi = passport(make_member("ravi@example.com"))
    assert (ravi["writing"], ravi["careers"], ravi["told_us"]) == ([], [], [])

    assert asha.post(f"/assignments/writings/{piece}/delete").status_code == 204
    assert passport(asha)["writing"] == []


def test_only_finished_projects_are_shown(asha: TestClient, make_member: MakeMember) -> None:
    work = {"result": "Made it", "finished": True}
    asha.put("/projects/paper-bridge/work", json=work)
    asha.put("/projects/weather-log/work", json=work)
    asha.put("/projects/battery-torch/work", json={"steps": ["draw"]})
    newest, older = passport(asha)["projects"]
    assert (newest["id"], older["id"]) == ("weather-log", "paper-bridge")
    assert older["title"] == "A bridge made of paper"
    assert "Recording results" in older["practised"]
    assert passport(make_member("ravi@example.com"))["projects"] == []
