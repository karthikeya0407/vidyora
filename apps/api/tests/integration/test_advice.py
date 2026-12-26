"""AI advice: permission, privacy, limits, costs and what happens when the AI fails."""

import json
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from vidyora.modules.ai.gateway import AI, get_ai
from vidyora.modules.ai.shapes import ModelFailed, Reply, Turn
from vidyora.modules.careers.load import load_careers

pytestmark = pytest.mark.integration

MakeMember = Callable[[str], TestClient]
WORST = 1000  # the most this pretend model can cost
QUESTION = {"question": "What is NEET?"}


@dataclass
class PretendModel:
    """Stands in for Claude. Nothing here uses the internet."""

    text: str = json.dumps({"answer": "An entrance exam.", "fact_keys": ["neet", "invented"]})
    declined: bool = False
    failure: ModelFailed | None = None
    during: Callable[[], object] | None = None
    seen: list[tuple[str, list[Turn]]] = field(default_factory=list)

    def most_it_can_cost(self, instructions: str, turns: list[Turn]) -> int:
        return WORST

    def cost(self, reply: Reply) -> int:
        return reply.input_tokens + reply.output_tokens

    def reply(self, instructions: str, turns: list[Turn], shape: type[BaseModel]) -> Reply:
        self.seen.append((instructions, turns))
        if self.during:
            self.during()
        if self.failure:
            raise self.failure
        return Reply(self.text, input_tokens=70, output_tokens=30, declined=self.declined)


@pytest.fixture
def asha(make_member: MakeMember, engine: Engine) -> TestClient:
    with Session(engine) as session:
        load_careers(session)
    client = make_member("asha@example.com")
    client.post("/careers/doctor/goal")
    client.post("/advice/turn-on")
    return client


def use(client: TestClient, ai: AI) -> None:
    app = client.app
    assert isinstance(app, FastAPI)
    app.dependency_overrides[get_ai] = lambda: ai


@pytest.fixture
def model(asha: TestClient) -> Iterator[PretendModel]:
    model = PretendModel()
    use(asha, AI(model=model, practice=False, monthly_limit=100_000))
    yield model


def ask(client: TestClient, question: str = "What is NEET?") -> tuple[int, str]:
    response = client.post("/advice/questions", json={"question": question})
    return response.status_code, response.json()["code"] if response.content else ""


def spent(engine: Engine) -> tuple[int, int]:
    with engine.connect() as connection:
        row = connection.execute(text("SELECT nanodollars, calls FROM ai_spending")).one_or_none()
        return (row[0], row[1]) if row else (0, 0)


def test_practice_mode_needs_no_key_and_costs_nothing(asha: TestClient, engine: Engine) -> None:
    assert ask(asha) == (204, "")
    page = asha.get("/advice").json()
    assert (page["practice"], page["left_today"]) == (True, 9)
    entry = page["entries"][0]
    assert entry["practice"] and "No AI wrote it" in entry["answer"]
    assert entry["facts"][0]["key"] == "subjects"
    assert spent(engine) == (0, 0)


def test_an_answer_is_saved_with_real_facts_only(
    asha: TestClient, model: PretendModel, engine: Engine
) -> None:
    assert ask(asha) == (204, "")
    entry = asha.get("/advice").json()["entries"][0]
    assert (entry["question"], entry["answer"]) == ("What is NEET?", "An entrance exam.")
    assert not entry["practice"]
    # "invented" is not a step on the roadmap, so it is dropped.
    assert [fact["key"] for fact in entry["facts"]] == ["neet"]
    assert entry["facts"][0]["source"]["url"].startswith("https://")
    assert spent(engine) == (100, 1)


def test_nothing_is_sent_without_permission(
    asha: TestClient, model: PretendModel, engine: Engine
) -> None:
    ask(asha)
    asha.post("/advice/turn-off")
    page = asha.get("/advice").json()
    assert not page["agreed"] and page["entries"] == []
    assert ask(asha) == (403, "ai_not_agreed")
    assert len(model.seen) == 1
    # Permission for another company is not permission for this one.
    asha.post("/advice/turn-on")
    with engine.begin() as connection:
        connection.execute(text("UPDATE ai_permissions SET company = 'Someone else'"))
    assert ask(asha) == (403, "ai_not_agreed")
    asha.post("/advice/turn-on")
    assert ask(asha) == (204, "")


def test_the_ai_is_told_only_what_the_page_shows(asha: TestClient, model: PretendModel) -> None:
    asha.put("/privacy/name", json={"display_name": "Zeenat Kapoor"})
    place = {"country_code": "IN", "region": "Kerala", "city": "Kochi"}
    asha.put("/profile/place", json=place)
    studies = {"education_level": "upper_secondary", "education_detail": "Hill School"}
    asha.put("/profile/studies", json=studies | {"stream": "Science", "subjects": ["Sanskrit"]})
    asha.put("/profile/time", json={"study_days": [6, 7], "daily_minutes": 60})
    goal = {"goal": "Doctor", "goal_reason": "Family illness", "other_goals": ["Lawyer"]}
    asha.put("/profile/goal", json=goal)
    ask(asha)
    instructions, turns = model.seen[0]
    sent = instructions + turns[-1].text
    for private in [
        "Zeenat", "asha@example.com", "2000", "Kerala", "Kochi", "Hill School", "illness", "Lawyer",
    ]:  # fmt: skip
        assert private not in sent, private
    for line in asha.get("/advice").json()["about_you"]:
        assert f"- {line['label']}: {line['value']}" in turns[-1].text
    for expected in ["Sanskrit", "Saturday, Sunday", "60 minutes", "Upper secondary"]:
        assert expected in sent
    # What the student writes never joins the rules.
    assert "Sanskrit" not in instructions and QUESTION["question"] not in instructions


def test_follow_ups_remember_only_this_career_and_no_practice(
    asha: TestClient, model: PretendModel
) -> None:
    use(asha, AI(model=None, practice=True, monthly_limit=0))
    ask(asha, "practice question")
    use(asha, AI(model=model, practice=False, monthly_limit=100_000))
    for number in range(5):
        ask(asha, f"question {number}")
    turns = model.seen[-1][1]
    assert [turn.role for turn in turns] == ["user", "assistant"] * 3 + ["user"]
    assert [turn.text for turn in turns[:-1:2]] == ["question 1", "question 2", "question 3"]
    asha.post("/careers/nurse/goal")
    ask(asha, "and now?")
    assert len(model.seen[-1][1]) == 1


def test_each_student_has_a_daily_limit(
    asha: TestClient, model: PretendModel, make_member: MakeMember
) -> None:
    assert [ask(asha)[0] for _ in range(11)] == [204] * 10 + [429]
    assert len(model.seen) == 10
    # Deleting the questions does not bring the limit back.
    asha.post("/advice/turn-off")
    asha.post("/advice/turn-on")
    assert ask(asha) == (429, "too_many_questions")
    assert asha.get("/advice").json()["left_today"] == 0
    ravi = make_member("ravi@example.com")
    ravi.post("/careers/doctor/goal")
    ravi.post("/advice/turn-on")
    assert ask(ravi) == (204, "")


def test_spending_stops_before_the_monthly_limit(
    asha: TestClient, model: PretendModel, engine: Engine
) -> None:
    # Room for one worst case and a little: the third question could go over, so it is refused.
    use(asha, AI(model=model, practice=False, monthly_limit=WORST + 150))
    assert [ask(asha)[0] for _ in range(3)] == [204, 204, 503]
    assert spent(engine) == (200, 2)
    assert asha.get("/advice").json()["left_today"] == 8
    use(asha, AI(model=model, practice=False, monthly_limit=0))
    assert ask(asha) == (503, "ai_month_full")
    assert len(model.seen) == 2


@pytest.mark.parametrize(("may_have_cost", "cost"), [(False, 0), (True, WORST)])
def test_a_failure_gives_the_question_back_and_never_hides_a_cost(
    asha: TestClient, model: PretendModel, engine: Engine, may_have_cost: bool, cost: int
) -> None:
    model.failure = ModelFailed("test", may_have_cost)
    assert ask(asha) == (502, "ai_no_answer")
    assert spent(engine)[0] == cost
    page = asha.get("/advice").json()
    assert (page["left_today"], page["entries"]) == (10, [])


@pytest.mark.parametrize("bad", ["", "{", '{"answer": " ", "fact_keys": []}', '{"answer": "x"}'])
def test_broken_answers_are_never_shown_but_are_paid_for(
    asha: TestClient, model: PretendModel, engine: Engine, bad: str
) -> None:
    model.text = bad
    assert ask(asha) == (502, "ai_no_answer")
    assert asha.get("/advice").json()["entries"] == []
    assert spent(engine) == (100, 1)


def test_a_declined_question_counts(asha: TestClient, model: PretendModel) -> None:
    model.declined = True
    assert ask(asha) == (422, "ai_declined")
    assert asha.get("/advice").json()["left_today"] == 9


def test_turning_off_while_the_ai_writes_keeps_nothing(
    asha: TestClient, model: PretendModel, engine: Engine
) -> None:
    def turn_off() -> None:
        with engine.begin() as connection:
            connection.execute(text("DELETE FROM ai_permissions"))

    model.during = turn_off
    assert ask(asha) == (403, "ai_not_agreed")
    assert asha.get("/advice").json()["entries"] == []


def test_leaving_vidyora_while_the_ai_writes_keeps_nothing(
    asha: TestClient, model: PretendModel, engine: Engine
) -> None:
    def leave() -> None:
        with engine.begin() as connection:
            connection.execute(text("DELETE FROM users"))

    model.during = leave
    assert ask(asha) == (403, "ai_not_agreed")
    with engine.connect() as connection:
        assert connection.execute(text("SELECT count(*) FROM advice_entries")).scalar() == 0


def test_no_key_in_production_means_no_ai(asha: TestClient) -> None:
    use(asha, AI(model=None, practice=False, monthly_limit=100))
    assert not asha.get("/advice").json()["available"]
    assert ask(asha) == (503, "ai_unavailable")


def test_bad_requests_are_refused(
    asha: TestClient, model: PretendModel, new_client: Callable[[], TestClient]
) -> None:
    for question in ["", "  a ", "x" * 501, "null\x00byte"]:
        assert ask(asha, question)[0] == 422
    asha.put("/profile/goal", json={"goal": "Astronaut"})
    assert ask(asha) == (409, "no_roadmap")
    visitor = new_client()
    assert visitor.get("/advice").status_code == 401
    assert visitor.post("/advice/turn-on").status_code == 401
    assert ask(visitor)[0] == 401
    asha.headers["origin"] = "https://evil.example"
    assert ask(asha)[0] == 403
    assert model.seen == []


def test_the_download_has_permission_and_advice(asha: TestClient, model: PretendModel) -> None:
    ask(asha)
    data = asha.get("/privacy/export").json()
    assert data["ai_permission"]["company"] == "Anthropic"
    record = data["ai_advice"][0]
    assert (record["career"], record["question"]) == ("doctor", "What is NEET?")
    assert record["answer"] == "An entrance exam."


def test_students_never_see_each_others_advice(
    asha: TestClient, model: PretendModel, make_member: MakeMember, app_engine: Engine
) -> None:
    ask(asha)
    ravi = make_member("ravi@example.com")
    ravi.post("/advice/turn-off")
    assert ravi.get("/advice").json()["entries"] == []
    assert len(asha.get("/advice").json()["entries"]) == 1
    ids = {"ravi": ravi.get("/auth/me").json()["id"], "asha": asha.get("/auth/me").json()["id"]}
    for user_id, visible in [("", 0), (ids["ravi"], 0), (ids["asha"], 1)]:
        with app_engine.begin() as connection:
            connection.execute(text("SELECT set_config('app.user_id', :id, true)"), {"id": user_id})
            for table in ["advice_entries", "ai_permissions"]:
                count = connection.execute(text(f"SELECT count(*) FROM {table}")).scalar()
                assert count == visible
