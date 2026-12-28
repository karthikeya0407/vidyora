"""Projects follow the goal, stay private, and reach a resume only when they are finished."""

from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from vidyora.modules.careers.load import load_careers

pytestmark = pytest.mark.integration

WORK = {
    "steps": ["guess", "base", "not-a-step"],
    "result": "Threw 15 times\nA clip on the nose added 2 metres",
    "link": "github.com/example",
}


def test_projects_for_the_goal_come_first(
    make_member: Callable[[str], TestClient], new_client: Callable[[], TestClient], engine: Engine
) -> None:
    with Session(engine) as session:
        load_careers(session)
    asha = make_member("asha@example.com")
    found = asha.get("/projects").json()
    assert found["goal"] is None
    assert len(found["projects"]) == 34
    assert not any(one["for_goal"] for one in found["projects"])

    asha.put("/profile/goal", json={"goal": "Pilot"})
    found = asha.get("/projects").json()
    assert found["goal"] == "Pilot"
    assert {one["id"] for one in found["projects"][:2]} == {"weather-log", "paper-plane-test"}
    assert [one["for_goal"] for one in found["projects"][:3]] == [True, True, False]
    assert new_client().get("/projects").status_code == 401


def test_work_is_saved_and_private(make_member: Callable[[str], TestClient]) -> None:
    asha, ravi = make_member("asha@example.com"), make_member("ravi@example.com")
    path = "/projects/paper-plane-test"
    assert asha.get(path).json()["work"] is None
    assert asha.put(f"{path}/work", json=WORK).status_code == 204
    work = asha.get(path).json()["work"]
    assert work["steps"] == ["base", "guess"]
    assert work["finished_at"] is None
    (row,) = [one for one in asha.get("/projects").json()["projects"] if one["steps_done"]]
    assert (row["id"], row["steps_done"], row["steps"]) == ("paper-plane-test", 2, 5)

    assert ravi.get(path).json()["work"] is None
    ravi.post(f"{path}/remove-work")
    (record,) = asha.get("/privacy/export").json()["projects"]
    assert record["project"] == "A fair test with paper planes"
    assert record["result"] == WORK["result"]
    assert ravi.get("/privacy/export").json()["projects"] == []

    assert asha.post(f"{path}/remove-work").status_code == 204
    assert asha.get(path).json()["work"] is None
    assert asha.get("/projects/nothing").status_code == 404
    assert asha.put("/projects/nothing/work", json=WORK).status_code == 404


def test_finishing_and_adding_to_the_resume(make_member: Callable[[str], TestClient]) -> None:
    asha = make_member("asha@example.com")
    path = "/projects/paper-plane-test"
    assert asha.put(f"{path}/work", json={"finished": True}).json()["code"] == "no_result"
    asha.put(f"{path}/work", json=WORK)
    assert asha.post(f"{path}/add-to-resume").json()["code"] == "not_finished"

    asha.put(f"{path}/work", json=WORK | {"finished": True})
    first = asha.get(path).json()
    assert first["in_resume"] is False
    asha.put(f"{path}/work", json=WORK | {"finished": True, "steps": []})
    again = asha.get(path).json()["work"]
    assert again["finished_at"] == first["work"]["finished_at"]

    asha.put("/resume", json={"name": "Asha Rao", "projects": [{"what": "Shop accounts"}]})
    assert asha.post(f"{path}/add-to-resume").status_code == 204
    resume = asha.get("/resume").json()["resume"]
    assert resume["name"] == "Asha Rao"
    added, older = resume["projects"]
    assert older["what"] == "Shop accounts"
    assert added["what"] == "A fair test with paper planes"
    assert (added["where"], added["details"]) == (WORK["link"], WORK["result"])
    assert asha.get(path).json()["in_resume"] is True
    # A second press must not write over what the student changed there.
    assert asha.post(f"{path}/add-to-resume").json()["code"] == "already_in_resume"

    asha.put("/resume", json={"projects": [{"what": str(number)} for number in range(6)]})
    assert asha.post(f"{path}/add-to-resume").json()["code"] == "resume_full"

    asha.put(f"{path}/work", json=WORK)  # open it again
    assert asha.get(path).json()["work"]["finished_at"] is None


def test_adding_to_a_resume_that_was_never_saved(make_member: Callable[[str], TestClient]) -> None:
    asha = make_member("asha@example.com")
    asha.put("/projects/paper-bridge/work", json=WORK | {"finished": True})
    asha.post("/projects/paper-bridge/add-to-resume")
    found = asha.get("/resume").json()
    assert found["saved"] is True
    assert found["resume"]["email"] == "asha@example.com"
    assert len(found["resume"]["projects"]) == 1
