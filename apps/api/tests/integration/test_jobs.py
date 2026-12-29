"""Every job can be found, opened and chosen, and stays apart from checked careers."""

import json
from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from vidyora.modules.careers.load import FILE as CAREERS
from vidyora.modules.careers.load import load_careers
from vidyora.modules.jobs.load import FILE, load_jobs

pytestmark = pytest.mark.integration
JOBS: list[dict[str, Any]] = json.loads(FILE.read_text(encoding="utf-8"))


@pytest.fixture
def asha(make_member: Callable[[str], TestClient], engine: Engine) -> TestClient:
    with Session(engine) as session:
        load_careers(session)
        load_jobs(session)
        load_jobs(session)  # loading again replaces, and never doubles
    return make_member("asha@example.com")


def find(client: TestClient, **wanted: str | int) -> dict[str, Any]:
    response = client.get("/jobs", params=wanted)
    assert response.status_code == 200, response.text
    found: dict[str, Any] = response.json()
    return found


def test_every_job_is_listed_once(asha: TestClient) -> None:
    first = find(asha)
    assert first["total"] == len(JOBS) > 900
    assert sum(field["jobs"] for field in first["fields"]) == len(JOBS)
    seen = [
        job["slug"]
        for page in range(1, first["pages"] + 1)
        for job in find(asha, page=page)["jobs"]
    ]
    assert sorted(seen) == sorted(job["slug"] for job in JOBS)
    assert find(asha, page=first["pages"] + 1)["jobs"] == []


def test_a_typing_mistake_and_strict_choices_still_lead_to_the_job(asha: TestClient) -> None:
    found = find(asha, q="ai enginner")
    assert found["corrected"] == "ai engineer"
    assert found["jobs"][0]["known_as"] == "AI Engineer"
    assert not any("Airline" in job["title"] for job in found["jobs"])
    # The list says this job needs more than a bachelor's degree.
    strict = find(asha, q="ai enginner", field="Computers and mathematics", education=4)
    assert (strict["total"], strict["corrected"]) == (0, "ai engineer")
    assert strict["elsewhere"] == found["total"]
    # Words that only the careers checked for India know are not mistakes.
    assert find(asha, q="ips officer")["corrected"] is None
    assert find(asha, q="qqqqzzzz")["corrected"] is None
    assert find(asha, q="surgeon")["corrected"] is None


def test_searching(asha: TestClient) -> None:
    def titles(**wanted: str | int) -> list[str]:
        return [job["title"] for job in find(asha, **wanted)["jobs"]]

    assert titles(q="surgeon")[0].startswith(("Orthopedic", "Oral", "Pediatric", "Surg"))
    assert titles(q="police")[0].startswith("Police")
    assert "Air Traffic Controllers" in titles(q="air traffic")
    assert "Flight Attendants" in titles(q="air hostess") + titles(q="stewardess")
    assert not any("Liaison" in title for title in titles(q="ias"))
    assert titles(q="zzz") == titles(q="%") == titles(q="(") == titles(q="\\") == []
    assert set(titles(field="Law")) == {j["title"] for j in JOBS if j["field"] == "Law"}
    assert all(job["education"] == 5 for job in find(asha, education=5)["jobs"])


def test_a_job_opens_and_becomes_a_goal_without_invented_steps(asha: TestClient) -> None:
    page = asha.get("/jobs/dental-hygienists").json()
    assert (page["title"], page["field"], page["education"]) == ("Dental Hygienists", "Health", 3)
    assert len(page["tasks"]) == 8
    assert asha.post("/jobs/dental-hygienists/goal").json()["goal"]["goal"] == "Dental Hygienists"
    roadmap = asha.get("/roadmap").json()
    assert (roadmap["career"], roadmap["steps"]) == (None, [])


def test_the_longest_title_can_be_a_goal(asha: TestClient) -> None:
    longest = max(JOBS, key=lambda job: len(job["title"]))
    goal = asha.post(f"/jobs/{longest['slug']}/goal").json()["goal"]["goal"]
    assert goal == longest["title"]


def test_no_job_has_the_same_title_as_a_checked_career() -> None:
    checked = {c["title"].lower() for c in json.loads(CAREERS.read_text("utf-8"))["careers"]}
    assert not checked & {job["title"].lower() for job in JOBS}


def test_strange_requests_and_visitors(
    asha: TestClient, new_client: Callable[[], TestClient]
) -> None:
    for wrong in [{"q": "x" * 101}, {"q": "\x00"}, {"education": 1}, {"page": 0}]:
        assert asha.get("/jobs", params=wrong).status_code == 422  # type: ignore[arg-type]
    assert asha.get("/jobs/wizard").json()["code"] == "job_not_found"
    assert asha.post("/jobs/wizard/goal").status_code == 404
    visitor = new_client()
    assert visitor.get("/jobs").status_code == 401
    assert visitor.get("/jobs/dental-hygienists").status_code == 401


def test_the_backend_cannot_change_jobs(asha: TestClient, app_engine: Engine) -> None:
    with (
        pytest.raises(DBAPIError, match="permission denied"),
        app_engine.begin() as connection,
    ):
        connection.execute(text("DELETE FROM jobs"))
