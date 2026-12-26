"""The roadmap follows the goal, remembers progress and stays private."""

from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from vidyora.modules.careers.load import load_careers

pytestmark = pytest.mark.integration

MakeMember = Callable[[str], TestClient]


@pytest.fixture
def asha(make_member: MakeMember, engine: Engine) -> TestClient:
    with Session(engine) as session:
        load_careers(session)
    client = make_member("asha@example.com")
    client.post("/careers/doctor/goal")
    return client


def mark(client: TestClient, key: str, status: str | None, slug: str = "doctor") -> Any:
    response = client.put(f"/roadmap/{slug}/steps/{key}", json={"status": status})
    assert response.status_code == 200, response.text
    return response.json()


def progress(roadmap: Any) -> list[str | None]:
    return [step["progress"] for step in roadmap["steps"]]


def test_steps_are_marked_and_the_next_one_is_found(asha: TestClient) -> None:
    start = asha.get("/roadmap").json()
    assert (start["goal"], start["career"]["slug"]) == ("Doctor", "doctor")
    assert start["next_key"] == "subjects"
    assert start["not_confirmed"]
    assert progress(start) == [None] * 4

    mark(asha, "neet", "done")
    after = mark(asha, "subjects", "not_for_me")
    assert progress(after) == ["not_for_me", None, "done", None]
    assert after["next_key"] == "age"
    assert after["steps"][2]["changed_at"]

    assert mark(asha, "subjects", "done")["steps"][0]["progress"] == "done"
    undone = mark(asha, "subjects", None)
    assert undone["next_key"] == "subjects"
    assert mark(asha, "subjects", None) == undone


def test_finishing_every_step_leaves_no_next_step(asha: TestClient) -> None:
    for step in asha.get("/roadmap").json()["steps"]:
        roadmap = mark(asha, step["key"], "done")
    assert roadmap["next_key"] is None


def test_progress_survives_a_change_of_goal(asha: TestClient) -> None:
    mark(asha, "subjects", "done")
    asha.post("/careers/nurse/goal")
    assert set(progress(asha.get("/roadmap").json())) == {None}
    asha.post("/careers/doctor/goal")
    assert progress(asha.get("/roadmap").json())[0] == "done"


def test_progress_survives_updating_the_career_facts(asha: TestClient, engine: Engine) -> None:
    mark(asha, "subjects", "done")
    with Session(engine) as session:
        load_careers(session)
    assert progress(asha.get("/roadmap").json())[0] == "done"


@pytest.mark.parametrize(
    ("goal", "slug"),
    [
        ("doctor", "doctor"),
        ("Graphic Designer", "designer"),
        ("chef", "cook"),
        ("Astronaut", None),
        ("Graphic", None),
    ],
)
def test_goals_in_the_students_own_words(asha: TestClient, goal: str, slug: str | None) -> None:
    asha.put("/profile/goal", json={"goal": goal})
    roadmap = asha.get("/roadmap").json()
    assert roadmap["goal"] == goal
    assert (roadmap["career"] or {}).get("slug") == slug


def test_no_goal_means_no_steps(asha: TestClient) -> None:
    asha.put("/profile/goal", json={"goal_undecided": True})
    empty = {"goal": None, "career": None, "steps": [], "next_key": None, "not_confirmed": []}
    assert asha.get("/roadmap").json() == empty


def test_other_countries_still_see_which_rules_these_are(asha: TestClient) -> None:
    asha.put("/profile/place", json={"country_code": "KE"})
    assert {step["country_code"] for step in asha.get("/roadmap").json()["steps"]} == {"IN"}


def test_bad_requests_are_refused(asha: TestClient, new_client: Callable[[], TestClient]) -> None:
    done = {"status": "done"}
    assert asha.put("/roadmap/doctor/steps/moon", json=done).json()["code"] == "step_not_found"
    assert asha.put("/roadmap/chef/steps/neet", json=done).status_code == 404
    assert asha.put("/roadmap/doctor/steps/neet", json={"status": "x"}).status_code == 422
    assert asha.put("/roadmap/doctor/steps/neet", json={}).status_code == 422
    visitor = new_client()
    assert visitor.get("/roadmap").status_code == 401
    assert visitor.put("/roadmap/doctor/steps/neet", json=done).status_code == 401


def test_students_have_separate_progress(asha: TestClient, make_member: MakeMember) -> None:
    mark(asha, "neet", "done")
    ravi = make_member("ravi@example.com")
    ravi.post("/careers/doctor/goal")
    assert set(progress(ravi.get("/roadmap").json())) == {None}
    mark(ravi, "neet", None)
    assert progress(asha.get("/roadmap").json())[2] == "done"


def test_the_download_has_progress_for_every_goal(asha: TestClient) -> None:
    mark(asha, "neet", "done")
    asha.post("/careers/nurse/goal")
    record = asha.get("/privacy/export").json()["roadmap_progress"][0]
    assert (record["career"], record["step"], record["status"]) == ("doctor", "neet", "done")


def test_the_database_itself_hides_other_progress(
    asha: TestClient, make_member: MakeMember, app_engine: Engine
) -> None:
    mark(asha, "neet", "done")
    ravi_id = make_member("ravi@example.com").get("/auth/me").json()["id"]
    asha_id = asha.get("/auth/me").json()["id"]
    for user_id, visible in [("", 0), (ravi_id, 0), (asha_id, 1)]:
        with app_engine.begin() as connection:
            connection.execute(text("SELECT set_config('app.user_id', :id, true)"), {"id": user_id})
            count = connection.execute(text("SELECT count(*) FROM step_progress")).scalar()
            assert count == visible
