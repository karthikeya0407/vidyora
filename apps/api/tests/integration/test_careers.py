"""Career facts always have a source, can be searched, and can become a goal."""

import json
from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from vidyora.modules.careers.load import FILE, load_careers

pytestmark = pytest.mark.integration


@pytest.fixture
def asha(make_member: Callable[[str], TestClient], engine: Engine) -> TestClient:
    with Session(engine) as session:
        load_careers(session)
    return make_member("asha@example.com")


def found(client: TestClient, query: str) -> list[str]:
    response = client.get("/careers", params={"q": query})
    assert response.status_code == 200, response.text
    return [career["title"] for career in response.json()]


def test_every_career_opens_and_every_fact_has_a_source(asha: TestClient) -> None:
    careers = asha.get("/careers").json()
    assert len(careers) == len(json.loads(FILE.read_text(encoding="utf-8"))["careers"])
    for career in careers:
        page = asha.get(f"/careers/{career['slug']}").json()
        assert page["tasks"]
        assert page["not_confirmed"]
        assert page["facts"]
        for fact in page["facts"]:
            assert fact["status"] == "official"
            assert fact["source"]["url"].startswith("https://")


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("doctor", ["Doctor", "Veterinarian"]),
        ("  MBBS ", ["Doctor"]),
        ("designer graphic", ["Designer"]),
        ("health", ["Dentist", "Doctor", "Nurse", "Pharmacist", "Physiotherapist", "Veterinarian"]),
        ("upsc", ["IAS officer", "IPS officer"]),
        (
            "ssc",
            [
                "Constable in the central police forces",
                "Government clerk through SSC",
                "Government officer through SSC",
            ],
        ),
        ("telangana police", ["Telangana police constable"]),
        ("data analyst", ["Data analyst"]),
        ("web developer", ["Web developer"]),
        ("digital marketing", ["Marketing officer"]),
        ("hr manager", ["HR officer"]),
        ("relationship manager", ["Bank relationship manager"]),
        ("agniveer", ["Air Force Agniveer", "Navy Agniveer", "Soldier"]),
        ("astronaut", []),
        ("%", []),
        ("_", []),
    ],
)
def test_search(asha: TestClient, query: str, expected: list[str]) -> None:
    assert found(asha, query) == expected


def test_no_name_means_two_careers() -> None:
    careers = json.loads(FILE.read_text(encoding="utf-8"))["careers"]
    names = [name.lower() for c in careers for name in [c["title"], *c["other_names"]]]
    assert len(names) == len(set(names))


def test_strange_searches_and_unknown_careers(asha: TestClient) -> None:
    assert asha.get("/careers", params={"q": "x" * 101}).status_code == 422
    assert asha.get("/careers", params={"q": "\x00"}).status_code == 422
    assert asha.get("/careers/astronaut").json()["code"] == "career_not_found"
    assert asha.post("/careers/astronaut/goal").status_code == 404


def test_choosing_a_goal_keeps_the_old_one_as_an_idea(asha: TestClient) -> None:
    asha.put(
        "/profile/goal",
        json={
            "goal": "Chef",
            "goal_reason": "Food",
            "other_goals": ["nurse"],
            "interests": ["Art"],
        },
    )
    for _ in range(2):  # choosing the same career twice changes nothing more
        goal = asha.post("/careers/nurse/goal").json()["goal"]
        assert (goal["goal"], goal["other_goals"]) == ("Nurse", ["Chef"])
        assert goal["goal_reason"] is None
        assert goal["interests"] == ["Art"]


def test_choosing_the_same_goal_keeps_its_reason(asha: TestClient) -> None:
    asha.put("/profile/goal", json={"goal": "doctor", "goal_reason": "To help"})
    assert asha.post("/careers/doctor/goal").json()["goal"]["goal_reason"] == "To help"


def test_choosing_a_goal_ends_undecided(asha: TestClient) -> None:
    asha.put("/profile/goal", json={"goal_undecided": True})
    goal = asha.post("/careers/doctor/goal").json()["goal"]
    assert (goal["goal"], goal["goal_undecided"]) == ("Doctor", False)


def test_a_full_list_of_ideas_is_never_cut_short(asha: TestClient) -> None:
    ideas: dict[str, Any] = {"goal": "Chef", "other_goals": [f"Idea {n}" for n in range(15)]}
    asha.put("/profile/goal", json=ideas)
    assert asha.post("/careers/doctor/goal").json()["code"] == "too_many_goals"
    assert asha.get("/profile").json()["goal"]["goal"] == "Chef"


def test_login_is_required(new_client: Callable[[], TestClient]) -> None:
    visitor = new_client()
    assert visitor.get("/careers").status_code == 401
    assert visitor.get("/careers/doctor").status_code == 401
    assert visitor.post("/careers/doctor/goal").status_code == 401


def test_loading_again_removes_what_left_the_file(asha: TestClient, engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO careers (slug, title, other_names, field, summary, tasks,"
                " not_confirmed) VALUES ('old', 'Old', '{}', 'x', 'x', '{}', '{}')"
            )
        )
    with Session(engine) as session:
        load_careers(session)
    assert asha.get("/careers/old").status_code == 404
    assert len(asha.get("/careers/doctor").json()["facts"]) == 4


def test_the_backend_cannot_change_facts(asha: TestClient, app_engine: Engine) -> None:
    for change in ["DELETE FROM career_facts", "UPDATE sources SET url = 'x'"]:
        with (
            pytest.raises(DBAPIError, match="permission denied"),
            app_engine.begin() as connection,
        ):
            connection.execute(text(change))


def test_a_verified_fact_must_have_a_source(asha: TestClient, engine: Engine) -> None:
    with (
        pytest.raises(DBAPIError, match="verified_needs_source"),
        engine.begin() as connection,
    ):
        connection.execute(text("UPDATE career_facts SET source_id = NULL"))
