"""Writing a resume: private, started from the profile, and never filled with guesses."""

from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.integration


def test_it_starts_with_what_the_student_told_us(make_member: Callable[[str], TestClient]) -> None:
    asha = make_member("asha@example.com")
    first = asha.get("/resume").json()
    assert first["saved"] is False
    assert first["resume"]["email"] == "asha@example.com"
    assert first["resume"]["education"] == []
    assert first["resume"]["skills"] == ""

    answers = {
        "place": {"country_code": "IN", "region": "Telangana", "city": "Warangal"},
        "studies": {
            "education_level": "undergraduate",
            "education_detail": "BCom, second year",
            "stream": "Computers",
        },
        "skills": {
            "skills": [
                {"label": "Excel", "level": "confident"},
                {"label": "Tally", "level": "comfortable"},
                {"label": "Python", "level": "beginner"},
            ]
        },
        "learning": {"language": "English"},
    }
    for step, answer in answers.items():
        assert asha.put(f"/profile/{step}", json=answer).is_success
    resume = asha.get("/resume").json()["resume"]
    assert resume["city"] == "Warangal, Telangana"
    assert resume["education"] == [
        {"what": "BCom, second year", "where": "", "when": "", "details": "Computers"}
    ]
    assert resume["skills"] == "Excel, Tally"
    assert resume["languages"] == "English"
    # Nothing was stored by looking.
    assert asha.get("/privacy/export").json()["resume"] is None


def test_saving_is_private_and_can_be_undone(
    make_member: Callable[[str], TestClient], new_client: Callable[[], TestClient]
) -> None:
    asha, ravi = make_member("asha@example.com"), make_member("ravi@example.com")
    written = {
        "name": " Asha\tRao ",
        "phone": "90000 00000",
        "experience": [{"what": "Shop helper", "details": "Served customers\r\nMarks > 90%\x00"}],
    }
    assert asha.put("/resume", json=written).status_code == 204
    assert asha.put("/resume", json=written | {"headline": "BCom student"}).status_code == 204
    found = asha.get("/resume").json()
    assert found["saved"] is True
    resume = found["resume"]
    assert (resume["name"], resume["headline"]) == ("Asha Rao", "BCom student")
    assert resume["experience"][0]["details"] == "Served customers\nMarks > 90%"
    # Only what the student left is kept, not the profile's version of it.
    assert resume["email"] == ""
    assert asha.get("/privacy/export").json()["resume"] == resume

    assert ravi.get("/resume").json()["saved"] is False
    ravi.post("/resume/start-again")
    assert asha.get("/resume").json()["saved"] is True

    again = asha.post("/resume/start-again").json()
    assert again["saved"] is False
    assert again["resume"]["phone"] == ""
    assert asha.get("/privacy/export").json()["resume"] is None

    stranger = new_client()
    assert stranger.get("/resume").status_code == 401
    assert stranger.put("/resume", json={}).status_code == 401
    assert stranger.post("/resume/start-again").status_code == 401


def test_limits(make_member: Callable[[str], TestClient]) -> None:
    asha = make_member("asha@example.com")
    for too_much in (
        {"name": "a" * 121},
        {"about": "a" * 601},
        {"education": [{"what": "a"}] * 7},
        {"projects": [{"details": "a" * 601}]},
    ):
        assert asha.put("/resume", json=too_much).status_code == 422
