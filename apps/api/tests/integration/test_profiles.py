"""Onboarding answers, and proof that students cannot reach each other's."""

from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text
from sqlalchemy.exc import DBAPIError

from tests.conftest import PASSWORD, Inbox

pytestmark = pytest.mark.integration

MakeMember = Callable[[str], TestClient]
PROFILE_TABLES = ["student_profiles", "career_goals", "profile_items"]


@pytest.fixture
def make_member(new_client: Callable[[], TestClient], inbox: Inbox) -> MakeMember:
    def make(email: str) -> TestClient:
        client = new_client()
        data = {"display_name": "A", "email": email, "password": PASSWORD}
        client.post("/auth/register", json=data | {"birth_date": "2000-01-15"})
        login = {"token": inbox.last_token(), "password": PASSWORD}
        assert client.post("/auth/verify-email", json=login).status_code == 200
        return client

    return make


@pytest.fixture
def asha(make_member: MakeMember) -> TestClient:
    return make_member("asha@example.com")


def put(client: TestClient, step: str, **answers: Any) -> Any:
    response = client.put(f"/profile/{step}", json=answers)
    assert response.status_code == 200, response.text
    return response.json()


def test_a_whole_onboarding_is_saved(asha: TestClient) -> None:
    assert asha.get("/profile").json()["next_step"] == "place"
    answers: dict[str, dict[str, Any]] = {
        "place": {"country_code": "IN", "region": "Telangana", "city": "Warangal"},
        "studies": {
            "education_level": "undergraduate",
            "education_detail": "BSc, second year",
            "stream": "Life sciences",
            "subjects": ["Botany", "Zoology"],
        },
        "goal": {
            "goal": "Wildlife vet",
            "goal_undecided": False,
            "goal_reason": "I grew up near a forest.\nI like animals.",
            "goal_knowledge": "some",
            "other_goals": ["Teacher"],
            "interests": ["Birds"],
        },
        "skills": {
            "skills": [{"label": "First aid", "level": "comfortable"}],
            "strengths": ["Patience"],
            "difficulties": ["Chemistry"],
        },
        "learning": {
            "language": "తెలుగు",
            "learning_styles": ["practice", "videos"],
            "budget": "free_only",
        },
        "time": {"study_days": [1, 3, 6], "daily_minutes": 45, "study_time": "evening"},
    }
    expected_next = ["studies", "goal", "skills", "learning", "time", None]
    for (step, data), following in zip(answers.items(), expected_next, strict=True):
        assert put(asha, step, **data)["next_step"] == following
    assert asha.get("/profile").json() == {"next_step": None} | answers


def test_every_question_can_be_skipped(asha: TestClient) -> None:
    for step in ["place", "studies", "goal", "skills", "learning", "time"]:
        result = asha.post("/profile/skip", json={"step": step}).json()
    assert result["next_step"] is None


def test_skipping_and_going_back_keep_answers_and_place(asha: TestClient) -> None:
    put(asha, "place", country_code="IN")
    put(asha, "studies", subjects=["History"])
    assert put(asha, "place", country_code="KE")["next_step"] == "goal"
    result = asha.post("/profile/skip", json={"step": "studies"}).json()
    assert result["next_step"] == "goal"
    assert result["studies"]["subjects"] == ["History"]


def test_reading_creates_nothing(asha: TestClient, engine: Engine) -> None:
    asha.get("/profile")
    with engine.connect() as connection:
        assert connection.execute(text("SELECT count(*) FROM student_profiles")).scalar() == 0


def test_swapping_goals_keeps_their_records(asha: TestClient, engine: Engine) -> None:
    def ids() -> dict[str, Any]:
        with engine.connect() as connection:
            return {t: i for t, i in connection.execute(text("SELECT title, id FROM career_goals"))}

    put(asha, "goal", goal="Doctor", other_goals=["Nurse", "Pilot"])
    before = ids()
    saved = put(asha, "goal", goal="Nurse", other_goals=["Doctor", "Chef"])["goal"]
    assert saved["goal"] == "Nurse"
    assert set(saved["other_goals"]) == {"Doctor", "Chef"}
    after = ids()
    assert (after["Doctor"], after["Nurse"]) == (before["Doctor"], before["Nurse"])
    assert "Pilot" not in after


def test_undecided_clears_the_main_goal_but_keeps_ideas(asha: TestClient) -> None:
    put(asha, "goal", goal="Doctor")
    saved = put(asha, "goal", goal="Doctor", goal_undecided=True, other_goals=["Chef"])["goal"]
    assert saved["goal"] is None
    assert saved["goal_undecided"] is True
    assert saved["other_goals"] == ["Chef"]


def test_repeats_are_removed(asha: TestClient) -> None:
    assert put(asha, "studies", subjects=["Maths", " maths ", "Art"])["studies"]["subjects"] == [
        "Maths",
        "Art",
    ]
    saved = put(asha, "goal", goal="Chef", other_goals=["chef", "Baker"])["goal"]
    assert saved["other_goals"] == ["Baker"]


@pytest.mark.parametrize(
    ("step", "answers"),
    [
        ("place", {"country_code": "India"}),
        ("place", {"city": "<script>"}),
        ("studies", {"education_level": "wizard"}),
        ("studies", {"subjects": [""]}),
        ("studies", {"subjects": [f"s{n}" for n in range(16)]}),
        ("goal", {"goal": "x" * 101}),
        ("skills", {"skills": [{"label": "Art", "level": "genius"}]}),
        ("time", {"study_days": [0]}),
        ("time", {"daily_minutes": 1440}),
    ],
)
def test_bad_answers_are_refused(asha: TestClient, step: str, answers: dict[str, Any]) -> None:
    assert asha.put(f"/profile/{step}", json=answers).status_code == 422


def test_login_is_required(new_client: Callable[[], TestClient]) -> None:
    visitor = new_client()
    assert visitor.get("/profile").status_code == 401
    assert visitor.put("/profile/place", json={}).status_code == 401
    assert visitor.post("/profile/skip", json={"step": "place"}).status_code == 401


def test_students_have_separate_profiles(asha: TestClient, make_member: MakeMember) -> None:
    put(asha, "goal", goal="Doctor", interests=["Biology"])
    ravi = make_member("ravi@example.com")
    assert ravi.get("/profile").json()["goal"]["goal"] is None
    put(ravi, "goal", goal="Lawyer")
    assert asha.get("/profile").json()["goal"]["goal"] == "Doctor"


def test_the_database_itself_hides_other_students(
    asha: TestClient, make_member: MakeMember, engine: Engine, app_engine: Engine
) -> None:
    """Even careless code that forgets to filter by student must see nothing."""
    put(asha, "goal", goal="Doctor", interests=["Biology"])
    ravi_id = make_member("ravi@example.com").get("/auth/me").json()["id"]
    asha_id = asha.get("/auth/me").json()["id"]
    set_user = text("SELECT set_config('app.user_id', :id, true)")

    for user_id, visible in [(None, 0), (ravi_id, 0), (asha_id, 1)]:
        with app_engine.begin() as connection:
            if user_id:
                connection.execute(set_user, {"id": user_id})
            for table in PROFILE_TABLES:
                count = connection.execute(text(f"SELECT count(*) FROM {table}")).scalar()
                assert count == visible, f"{table} as {user_id}"

    with app_engine.begin() as connection:
        connection.execute(set_user, {"id": ravi_id})
        assert connection.execute(text("UPDATE career_goals SET title = 'x'")).rowcount == 0
        assert connection.execute(text("DELETE FROM profile_items")).rowcount == 0
    with pytest.raises(DBAPIError, match="row-level security"), app_engine.begin() as connection:
        connection.execute(set_user, {"id": ravi_id})
        connection.execute(
            text("INSERT INTO student_profiles (user_id) VALUES (:id)"), {"id": asha_id}
        )


def test_the_backend_account_is_restricted(app_engine: Engine) -> None:
    with app_engine.connect() as connection:
        powers = connection.execute(
            text(
                "SELECT rolsuper, rolbypassrls, rolcreatedb, rolcreaterole FROM pg_roles "
                "WHERE rolname = current_user"
            )
        ).one()
        assert not any(powers)
        protected = connection.execute(
            text("SELECT relname FROM pg_class WHERE relrowsecurity AND relkind = 'r'")
        ).scalars()
        assert set(protected) == set(PROFILE_TABLES)
    for forbidden in ["DROP TABLE users", "DELETE FROM audit_events", "CREATE TABLE x (y int)"]:
        with (
            pytest.raises(DBAPIError, match="must be owner|permission denied"),
            app_engine.begin() as connection,
        ):
            connection.execute(text(forbidden))
