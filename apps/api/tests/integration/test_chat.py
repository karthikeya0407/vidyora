"""Chats: permission, privacy, memory, limits, costs and what happens when the AI fails."""

import json
import re
from base64 import b64encode
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from time import monotonic, sleep
from typing import Any, Literal

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from vidyora.modules.ai import gateway, stream
from vidyora.modules.ai.gateway import AI, get_ai
from vidyora.modules.ai.shapes import ModelFailed, Reply, Turn
from vidyora.modules.careers.load import load_careers
from vidyora.modules.chat import service
from vidyora.modules.chat.facts_tag import FactsFilter

pytestmark = pytest.mark.integration

MakeMember = Callable[[str], TestClient]
WORST = 1000  # the most this pretend model can cost
OLD_ID = "00000000-0000-0000-0000-000000000001"


@dataclass
class PretendModel:
    """Stands in for Claude. Nothing here uses the internet."""

    text: str = "An entrance exam.\n<facts>doctor/neet, doctor/invented</facts>"
    ending: Literal["finished", "too_long", "declined", "broken"] = "finished"
    failure: ModelFailed | None = None
    during: Callable[[], object] | None = None
    seen: list[tuple[str, list[Turn]]] = field(default_factory=list)

    def most_it_can_cost(self, instructions: str, turns: list[Turn]) -> int:
        return WORST

    def write(self, instructions: str, turns: list[Turn]) -> Iterator[str | Reply]:
        self.seen.append((instructions, turns))
        yield from re.findall(r"(?s).{1,4}", self.text)
        if self.during:
            self.during()
        if self.failure:
            raise self.failure
        yield Reply(self.ending, cost=100, input_tokens=70, output_tokens=30)


@pytest.fixture(autouse=True)
def no_pauses(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(gateway, "PRACTICE_PAUSE", 0)


@pytest.fixture
def asha(make_member: MakeMember, engine: Engine) -> TestClient:
    with Session(engine) as session:
        load_careers(session)
    client = make_member("asha@example.com")
    client.post("/careers/doctor/goal")
    client.post("/chats/turn-on")
    return client


def use(client: TestClient, ai: AI) -> None:
    app = client.app
    assert isinstance(app, FastAPI)
    app.dependency_overrides[get_ai] = lambda: ai


@pytest.fixture
def model(asha: TestClient) -> PretendModel:
    model = PretendModel()
    use(asha, AI(model=model, practice=False, monthly_limit=100_000))
    return model


def ask(
    client: TestClient, question: str = "What is NEET?", chat_id: str | None = None
) -> tuple[str, str]:
    """Returns the text that was shown, then the chat's id or the problem's code."""
    response = client.post("/chats/messages", json={"text": question, "chat_id": chat_id})
    if response.status_code != 200:
        return "", response.json()["code"]
    events = [json.loads(line) for line in response.text.splitlines() if line]
    last = events[-1]
    shown = "".join(event["text"] for event in events[1:-1])
    return shown, last["chat_id"] if last["type"] == "done" else last["code"]


def read(client: TestClient, chat_id: str) -> Any:
    return client.get(f"/chats/{chat_id}").json()


def home(client: TestClient) -> Any:
    return client.get("/chats").json()


def spent(engine: Engine) -> tuple[int, int]:
    with engine.connect() as connection:
        row = connection.execute(text("SELECT nanodollars, calls FROM ai_spending")).one_or_none()
        return (row[0], row[1]) if row else (0, 0)


def test_practice_mode_needs_no_key_and_costs_nothing(asha: TestClient, engine: Engine) -> None:
    shown, chat_id = ask(asha)
    assert "No AI wrote it" in shown
    page = home(asha)
    assert page["practice"]
    turn = read(asha, chat_id)["turns"][0]
    assert turn["practice"] and turn["answer"] == shown.strip()
    assert spent(engine) == (0, 0)


def test_an_answer_arrives_in_pieces_and_is_saved_with_real_facts_only(
    asha: TestClient, model: PretendModel, engine: Engine
) -> None:
    response = asha.post("/chats/messages", json={"text": "What is NEET?"})
    assert "no-transform" in response.headers["cache-control"]
    assert response.text.count('"text"') > 4
    assert "facts>" not in response.text
    chat = read(asha, home(asha)["chats"][0]["id"])
    turn = chat["turns"][0]
    assert (chat["title"], turn["question"]) == ("What is NEET?", "What is NEET?")
    assert (turn["answer"], turn["practice"], turn["finished"]) == (
        "An entrance exam.",
        False,
        True,
    )
    # "invented" is not a real fact, so it is dropped.
    assert [(fact["career"], fact["key"]) for fact in turn["facts"]] == [("Doctor", "neet")]
    assert turn["facts"][0]["source"]["url"].startswith("https://")
    assert spent(engine) == (100, 1)


def test_a_chat_remembers_and_a_new_chat_does_not(asha: TestClient, model: PretendModel) -> None:
    _, first = ask(asha, "First question")
    _, same = ask(asha, "Second question", first)
    assert same == first
    turns = model.seen[-1][1]
    assert [turn.role for turn in turns] == ["user", "assistant", "user"]
    assert turns[0].text.startswith("About me") and turns[0].text.endswith("First question")
    assert (turns[1].text, turns[2].text) == ("An entrance exam.", "Second question")
    assert [turn["question"] for turn in read(asha, first)["turns"]] == [
        "First question", "Second question",
    ]  # fmt: skip
    _, other = ask(asha, "Something else")
    assert len(model.seen[-1][1]) == 1
    # The chat used last is on top.
    ask(asha, "Back again", first)
    assert [chat["id"] for chat in home(asha)["chats"]] == [first, other]


def test_long_chats_forget_the_oldest_part_and_practice(
    asha: TestClient, model: PretendModel, monkeypatch: pytest.MonkeyPatch
) -> None:
    use(asha, AI(model=None, practice=True, monthly_limit=0))
    _, chat_id = ask(asha, "practice question")
    use(asha, AI(model=model, practice=False, monthly_limit=100_000))
    monkeypatch.setattr(service, "MOST_REMEMBERED", 60)
    for number in range(4):
        ask(asha, f"question {number}", chat_id)
    sent = "".join(turn.text for turn in model.seen[-1][1])
    assert "practice" not in sent and "question 0" not in sent
    assert "question 1" in sent and "question 2" in sent
    # The latest answer is remembered even when it is longer than the limit.
    monkeypatch.setattr(service, "MOST_REMEMBERED", 1)
    ask(asha, "and now?", chat_id)
    assert len(model.seen[-1][1]) == 3


def test_the_ai_gets_facts_about_the_careers_in_the_chat(
    asha: TestClient, model: PretendModel
) -> None:
    _, chat_id = ask(asha, "Is being a pilot hard?")
    assert "doctor/subjects" in model.seen[-1][0] and "pilot/medical" in model.seen[-1][0]
    assert "chartered-accountant/final" not in model.seen[-1][0]
    ask(asha, "And as a CA?", chat_id)
    assert "pilot/medical" in model.seen[-1][0]
    assert "chartered-accountant/final" in model.seen[-1][0]
    ask(asha, "Where can I buy a cap?")
    assert "chartered-accountant/final" not in model.seen[-1][0]
    # Students can chat before they have chosen a career.
    asha.put("/profile/goal", json={"goal": "Astronaut"})
    shown, _ = ask(asha, "Explain gravity")
    assert shown.strip() == "An entrance exam."
    assert "doctor/subjects" not in model.seen[-1][0]


def test_nothing_is_sent_without_permission(
    asha: TestClient, model: PretendModel, engine: Engine
) -> None:
    _, chat_id = ask(asha)
    asha.post("/chats/turn-off")
    page = home(asha)
    assert not page["agreed"] and page["chats"] == []
    assert asha.get(f"/chats/{chat_id}").status_code == 404
    assert ask(asha)[1] == "ai_not_agreed"
    assert len(model.seen) == 1
    # Permission for another company is not permission for this one.
    asha.post("/chats/turn-on")
    with engine.begin() as connection:
        connection.execute(text("UPDATE ai_permissions SET company = 'Someone else'"))
    assert ask(asha)[1] == "ai_not_agreed"
    asha.post("/chats/turn-on")
    assert ask(asha)[0]


def test_the_ai_is_told_only_what_the_page_shows(asha: TestClient, model: PretendModel) -> None:
    asha.put("/privacy/name", json={"display_name": "Zeenat Kapoor"})
    place = {"country_code": "IN", "region": "Kerala", "city": "Kochi"}
    asha.put("/profile/place", json=place)
    studies = {"education_level": "upper_secondary", "education_detail": "Hill School"}
    asha.put("/profile/studies", json=studies | {"stream": "Science", "subjects": ["Sanskrit"]})
    asha.put("/profile/time", json={"study_days": [6, 7], "daily_minutes": 60})
    goal = {"goal": "Doctor", "goal_reason": "Family illness", "other_goals": ["Ballet dancer"]}
    asha.put("/profile/goal", json=goal)
    ask(asha, "Zebra question")
    instructions, turns = model.seen[0]
    sent = instructions + turns[-1].text
    for private in [
        "Zeenat", "asha@example.com", "2000", "Kerala", "Kochi", "Hill School", "illness", "Ballet",
    ]:  # fmt: skip
        assert private not in sent, private
    for line in home(asha)["about_you"]:
        assert f"- {line['label']}: {line['value']}" in turns[-1].text
    for expected in ["Sanskrit", "Saturday, Sunday", "60 minutes", "Upper secondary"]:
        assert expected in sent
    # What the student writes never joins the rules.
    assert "Sanskrit" not in instructions and "Zebra" not in instructions


def test_a_student_can_send_as_many_messages_as_they_like(
    asha: TestClient, model: PretendModel
) -> None:
    assert all(ask(asha)[0] for _ in range(25))
    assert len(model.seen) == 25


def test_spending_stops_before_the_monthly_limit(
    asha: TestClient, model: PretendModel, engine: Engine
) -> None:
    # Room for one worst case and a little: the third message could go over, so it is refused.
    use(asha, AI(model=model, practice=False, monthly_limit=WORST + 150))
    assert ask(asha)[0] and ask(asha)[0]
    assert ask(asha) == ("", "ai_month_full")
    assert spent(engine) == (200, 2)
    assert len(model.seen) == 2


@pytest.mark.parametrize(("may_have_cost", "cost"), [(False, 0), (True, WORST)])
def test_a_failure_saves_nothing_and_never_hides_a_cost(
    asha: TestClient, model: PretendModel, engine: Engine, may_have_cost: bool, cost: int
) -> None:
    model.failure = ModelFailed("test", may_have_cost)
    assert ask(asha)[1] == "ai_no_answer"
    assert spent(engine)[0] == cost
    assert home(asha)["chats"] == []


def test_an_unexpected_mistake_is_reported_without_the_students_words(
    asha: TestClient, model: PretendModel, caplog: pytest.LogCaptureFixture
) -> None:
    def fail() -> None:
        raise ValueError("What is NEET?")

    model.during = fail
    assert ask(asha)[1] == "ai_no_answer"
    assert "ValueError" in caplog.text and "NEET" not in caplog.text


@pytest.mark.parametrize("ending", ["broken", "declined"])
def test_half_answers_are_not_saved_but_are_paid_for(
    asha: TestClient, model: PretendModel, engine: Engine, ending: Literal["broken", "declined"]
) -> None:
    model.ending = ending
    declined = ending == "declined"
    assert ask(asha)[1] == ("ai_declined" if declined else "ai_no_answer")
    assert spent(engine) == (100, 1)
    assert home(asha)["chats"] == []


def test_an_empty_answer_is_a_failure_and_a_long_one_is_marked(
    asha: TestClient, model: PretendModel
) -> None:
    model.text = "\n<facts>doctor/neet</facts>"
    assert ask(asha)[1] == "ai_no_answer"
    model.text, model.ending = "Very long", "too_long"
    _, chat_id = ask(asha)
    assert not read(asha, chat_id)["turns"][0]["finished"]


@pytest.mark.parametrize("table", ["ai_permissions", "users"])
def test_leaving_while_the_ai_writes_keeps_nothing(
    asha: TestClient, model: PretendModel, engine: Engine, table: str
) -> None:
    def leave() -> None:
        with engine.begin() as connection:
            connection.execute(text(f"DELETE FROM {table}"))

    model.during = leave
    assert ask(asha)[1] == "ai_not_agreed"
    with engine.connect() as connection:
        assert connection.execute(text("SELECT count(*) FROM chat_turns")).scalar() == 0


def test_a_chat_can_be_deleted_even_while_the_ai_writes(
    asha: TestClient, model: PretendModel, engine: Engine
) -> None:
    _, chat_id = ask(asha)
    _, other = ask(asha)

    def remove() -> None:
        with engine.begin() as connection:
            connection.execute(text("DELETE FROM chats WHERE id = :id"), {"id": chat_id})

    model.during = remove
    assert ask(asha, "More", chat_id)[1] == "chat_not_found"
    assert asha.post(f"/chats/{other}/delete").status_code == 204
    assert home(asha)["chats"] == []
    assert ask(asha, "More", other)[1] == "chat_not_found"


def test_no_key_in_production_means_no_ai(asha: TestClient) -> None:
    use(asha, AI(model=None, practice=False, monthly_limit=100))
    assert not home(asha)["available"]
    assert ask(asha)[1] == "ai_unavailable"


def test_bad_requests_are_refused(
    asha: TestClient, model: PretendModel, new_client: Callable[[], TestClient]
) -> None:
    for question in ["", "  a ", "x" * 4001, "null\x00byte"]:
        assert asha.post("/chats/messages", json={"text": question}).status_code == 422
    assert ask(asha, "Hello", OLD_ID)[1] == "chat_not_found"
    visitor = new_client()
    for path in ["/chats", f"/chats/{OLD_ID}"]:
        assert visitor.get(path).status_code == 401
    for path in ["/chats/turn-on", "/chats/messages", f"/chats/{OLD_ID}/delete"]:
        assert visitor.post(path, json={"text": "Hello"}).status_code == 401
    asha.headers["origin"] = "https://evil.example"
    assert asha.post("/chats/messages", json={"text": "Hello"}).status_code == 403
    assert model.seen == []


def test_the_download_has_permission_and_chats(asha: TestClient, model: PretendModel) -> None:
    ask(asha)
    data = asha.get("/privacy/export").json()
    assert data["ai_permission"]["company"] == "Anthropic"
    chat = data["ai_chats"][0]
    assert chat["title"] == "What is NEET?"
    assert chat["questions"][0]["answer"] == "An entrance exam."


def test_students_never_see_or_change_each_others_chats(
    asha: TestClient, model: PretendModel, make_member: MakeMember, app_engine: Engine
) -> None:
    asha.post("/chats/allow-pdf-pages")
    chat_id = show(asha, add_pdf(asha), [1])[1]["chat_id"]
    ravi = make_member("ravi@example.com")
    ravi.post("/chats/turn-on")
    assert ravi.get(f"/chats/{chat_id}").status_code == 404
    assert ravi.post(f"/chats/{chat_id}/delete").status_code == 404
    assert ask(ravi, "Let me in", chat_id)[1] == "chat_not_found"
    ravi.post("/chats/turn-off")
    assert home(ravi)["chats"] == []
    assert len(read(asha, chat_id)["turns"]) == 1
    ids = {"ravi": ravi.get("/auth/me").json()["id"], "asha": asha.get("/auth/me").json()["id"]}
    for user_id, visible in [("", 0), (ids["ravi"], 0), (ids["asha"], 1)]:
        with app_engine.begin() as connection:
            connection.execute(text("SELECT set_config('app.user_id', :id, true)"), {"id": user_id})
            for table in ["chats", "chat_turns", "chat_pages", "ai_permissions"]:
                count = connection.execute(text(f"SELECT count(*) FROM {table}")).scalar()
                assert count == visible, table


@pytest.mark.parametrize("size", [1, 3, 100])
@pytest.mark.parametrize(
    ("whole", "shown", "facts"),
    [
        ("Hi\n<facts>a/b, c-d/e</facts>", "Hi\n", ["a/b", "c-d/e"]),
        ("Hi <facts>a/b", "Hi ", ["a/b"]),
        ("If a < b and <fact", "If a < b and <fact", []),
        ("No facts", "No facts", []),
    ],
)
def test_the_facts_line_never_shows(size: int, whole: str, shown: str, facts: list[str]) -> None:
    tag = FactsFilter()
    text_ = "".join(tag.add(whole[at : at + size]) for at in range(0, len(whole), size))
    rest, named = tag.finish()
    assert (text_ + rest, named) == (shown, facts)


def settings(client: TestClient, share: bool = False, notes: tuple[str, ...] = ()) -> int:
    data = {"share_results": share, "notes": list(notes)}
    return client.put("/chats/settings", json=data).status_code


def told(client: TestClient) -> dict[str, str]:
    return {line["label"]: line["value"] for line in home(client)["about_you"]}


def test_the_way_of_explaining_is_followed_and_remembered(
    asha: TestClient, model: PretendModel
) -> None:
    assert home(asha)["settings"]["way"] is None
    asha.post("/chats/messages", json={"text": "What is a cell?", "way": "notes"})
    assert "short revision notes" in model.seen[0][1][-1].text
    page = home(asha)
    assert page["settings"]["way"] == "notes"
    # The chat shows only what the student typed, and an old wish is not sent again.
    chat_id = page["chats"][0]["id"]
    assert read(asha, chat_id)["turns"][0]["question"] == "What is a cell?"
    ask(asha, "And a tissue?", chat_id)
    assert all("revision notes" not in turn.text for turn in model.seen[1][1])
    assert home(asha)["settings"]["way"] is None
    wrong = asha.post("/chats/messages", json={"text": "Hello", "way": "rudely"})
    assert wrong.status_code == 422


def test_notes_are_sent_shown_and_deleted_with_the_ai(
    asha: TestClient, model: PretendModel, make_member: MakeMember
) -> None:
    note = "Use cricket examples"
    assert settings(asha, notes=(f" {note} ", note)) == 204
    assert told(asha)["Please remember"] == note
    asha.post("/chats/messages", json={"text": "What is a cell?", "way": "simple"})
    assert note in model.seen[0][1][0].text
    # Choosing a way does not lose the notes, and changing the notes does not lose the way.
    assert settings(asha, notes=(note, "I study at night")) == 204
    assert home(asha)["settings"] == {
        "way": "simple",
        "share_results": False,
        "notes": [note, "I study at night"],
    }
    record = asha.get("/privacy/export").json()["ai_chat_settings"]
    assert record["asked_to_remember"] == [note, "I study at night"]
    assert home(make_member("ravi@example.com"))["settings"]["notes"] == []

    for bad in (("x" * 201,), ("two\nlines",), tuple(f"note {n}" for n in range(11))):
        assert settings(asha, notes=bad) == 422
    asha.post("/chats/turn-off")
    assert settings(asha, notes=(note,)) == 403
    asha.post("/chats/turn-on")
    assert home(asha)["settings"] == {"way": None, "share_results": False, "notes": []}


def test_results_are_sent_only_if_the_student_allows_it(
    asha: TestClient, model: PretendModel
) -> None:
    test = asha.post("/practice/tests", json={"subject": "maths", "timed": False}).json()["id"]
    assert asha.post(f"/practice/tests/{test}/finish").status_code == 204
    writing = {"text": "My secret essay", "checks": []}
    asha.post("/assignments/tasks/precis-sleep/hand-in", json=writing)
    ask(asha)
    assert "Latest practice tests" not in told(asha)
    assert "practice tests" not in model.seen[0][1][0].text

    assert settings(asha, share=True) == 204
    assert told(asha)["Latest practice tests"] == "Maths: 0 of 10 right"
    assert told(asha)["Writing handed in"] == "Sleep and study"
    ask(asha)
    sent = model.seen[1][1][0].text
    assert "Maths: 0 of 10 right" in sent
    assert "My secret essay" not in sent
    settings(asha, share=False)
    assert "Latest practice tests" not in told(asha)


def wait_for(happened: Callable[[], bool]) -> bool:
    """The real cost arrives a moment after the student sees that the answer has stopped."""
    end = monotonic() + 5
    while not happened() and monotonic() < end:
        sleep(0.02)
    return happened()


def stop_all(client: TestClient) -> None:
    """Presses Stop for every answer that is being written."""
    for answer_id in list(stream._listeners):
        assert client.post("/chats/stop", json={"answer_id": str(answer_id)}).status_code == 204


@dataclass
class StoppedModel(PretendModel):
    """The student presses Stop after some pieces have arrived."""

    stop: Callable[[], object] = lambda: None
    after: int = 1

    def write(self, instructions: str, turns: list[Turn]) -> Iterator[str | Reply]:
        for number, piece in enumerate(super().write(instructions, turns)):
            if number == self.after:
                self.stop()
            yield piece


def test_a_stopped_answer_keeps_its_first_part_and_its_real_cost(
    asha: TestClient, engine: Engine
) -> None:
    model = StoppedModel(text="One two three four five", stop=lambda: stop_all(asha), after=2)
    use(asha, AI(model=model, practice=False, monthly_limit=100_000))
    shown, chat_id = ask(asha)
    assert shown == "One two "
    turn = read(asha, chat_id)["turns"][0]
    assert (turn["answer"], turn["stopped"], turn["finished"]) == ("One two", True, True)
    assert wait_for(lambda: spent(engine) == (100, 1))
    assert wait_for(lambda: not stream._listeners)


def test_stopping_before_the_first_word_saves_nothing(asha: TestClient, engine: Engine) -> None:
    model = StoppedModel(stop=lambda: stop_all(asha), after=0)
    use(asha, AI(model=model, practice=False, monthly_limit=100_000))
    assert ask(asha) == ("", None)
    assert wait_for(lambda: spent(engine) == (100, 1))
    assert home(asha)["chats"] == []


def test_nobody_can_stop_another_students_answer(asha: TestClient, make_member: MakeMember) -> None:
    ravi = make_member("ravi@example.com")
    model = StoppedModel(text="One two three", stop=lambda: stop_all(ravi))
    use(asha, AI(model=model, practice=False, monthly_limit=100_000))
    assert ask(asha)[0] == "One two three"


def again(client: TestClient, chat_id: str, turn_id: str) -> int:
    return client.post(f"/chats/{chat_id}/again", json={"turn_id": turn_id}).status_code


def test_trying_again_replaces_only_the_last_answer(
    asha: TestClient, model: PretendModel, make_member: MakeMember
) -> None:
    _, chat_id = ask(asha, "What is NEET?")
    ask(asha, "And JEE?", chat_id)
    first, last = read(asha, chat_id)["turns"]
    asha.put(f"/chats/turns/{last['id']}/rating", json={"helpful": False})
    model.text = "A clearer answer."
    assert again(asha, chat_id, first["id"]) == 409
    assert again(asha, chat_id, last["id"]) == 200
    # The AI sees its first answer, so that the new one can be different.
    sent = model.seen[-1][1]
    assert [turn.role for turn in sent] == ["user", "assistant", "user", "assistant", "user"]
    assert "And JEE?" in sent[2].text and "different" in sent[4].text
    turns = read(asha, chat_id)["turns"]
    assert [turn["id"] for turn in turns] == [first["id"], last["id"]]
    assert (turns[1]["question"], turns[1]["answer"]) == ("And JEE?", "A clearer answer.")
    assert turns[1]["helpful"] is None and turns[0]["answer"] == first["answer"]

    ravi = make_member("ravi@example.com")
    ravi.post("/chats/turn-on")
    assert again(ravi, chat_id, last["id"]) == 404

    # Stopping or failing keeps the answer that was there.
    use(
        asha,
        AI(model=StoppedModel(stop=lambda: stop_all(asha)), practice=False, monthly_limit=100_000),
    )
    assert again(asha, chat_id, last["id"]) == 200
    model.failure = ModelFailed("test", may_have_cost=False)
    use(asha, AI(model=model, practice=False, monthly_limit=100_000))
    assert again(asha, chat_id, last["id"]) == 200
    assert read(asha, chat_id)["turns"][1]["answer"] == "A clearer answer."


def test_trying_a_sample_again_asks_the_real_ai_the_question(asha: TestClient) -> None:
    _, chat_id = ask(asha, "What is NEET?")
    turn = read(asha, chat_id)["turns"][0]
    model = PretendModel(text="Real.")
    use(asha, AI(model=model, practice=False, monthly_limit=100_000))
    assert again(asha, chat_id, turn["id"]) == 200
    (sent,) = model.seen[0][1]
    assert sent.text.endswith("What is NEET?")
    turn = read(asha, chat_id)["turns"][0]
    assert (turn["answer"], turn["practice"]) == ("Real.", False)


def test_an_answer_can_be_rated_only_by_its_student(
    asha: TestClient, model: PretendModel, make_member: MakeMember
) -> None:
    _, chat_id = ask(asha)
    path = f"/chats/turns/{read(asha, chat_id)['turns'][0]['id']}/rating"
    ravi = make_member("ravi@example.com")
    assert ravi.put(path, json={"helpful": False}).status_code == 404
    for helpful in (True, False, None):
        assert asha.put(path, json={"helpful": helpful}).status_code == 204
        assert read(asha, chat_id)["turns"][0]["helpful"] is helpful


def add_pdf(client: TestClient) -> str:
    response = client.post("/pdfs", content=b"%PDF-1.7", headers={"x-file-name": "Zebra.pdf"})
    return str(response.json()["id"])


def picture(page: int) -> bytes:
    return b"\xff\xd8\xff" + bytes([page])


def show(
    client: TestClient, pdf_id: str, pages: list[int], chat_id: str | None = None
) -> tuple[int, Any]:
    """Asks about pages of a PDF. Returns the status, then the last event or the problem."""
    pictures = [{"page": page, "picture": b64encode(picture(page)).decode()} for page in pages]
    body = {"text": "Explain", "chat_id": chat_id, "pdf": {"pdf_id": pdf_id, "pages": pictures}}
    response = client.post("/chats/messages", json=body)
    if response.status_code != 200:
        return response.status_code, response.json()
    return 200, json.loads(response.text.splitlines()[-1])


def seen_pages(model: PretendModel) -> list[list[str]]:
    return [[one.name for one in turn.pictures] for turn in model.seen[-1][1]]


def test_pages_need_their_own_permission(asha: TestClient, model: PretendModel) -> None:
    pdf_id = add_pdf(asha)
    assert not home(asha)["agreed_to_pdf_pages"]
    status, problem = show(asha, pdf_id, [1])
    assert (status, problem["code"]) == (403, "pdf_pages_not_agreed")
    asha.post("/chats/allow-pdf-pages")
    assert home(asha)["agreed_to_pdf_pages"]
    assert show(asha, pdf_id, [1])[0] == 200
    # Turning the AI off takes this permission back too.
    asha.post("/chats/turn-off")
    assert asha.post("/chats/allow-pdf-pages").json()["code"] == "ai_not_agreed"
    asha.post("/chats/turn-on")
    assert not home(asha)["agreed_to_pdf_pages"]
    assert len(model.seen) == 1


def test_only_the_chosen_pages_are_sent_and_the_chat_remembers_them(
    asha: TestClient, model: PretendModel
) -> None:
    pdf_id = add_pdf(asha)
    asha.post("/chats/allow-pdf-pages")
    ask(asha)
    assert "own PDF" not in model.seen[-1][0]
    chat_id = show(asha, pdf_id, [6, 5])[1]["chat_id"]
    instructions, turns = model.seen[-1]
    assert "own PDF" in instructions
    assert [one.jpeg for one in turns[0].pictures] == [picture(5), picture(6)]
    assert "Zebra" not in instructions + turns[0].text  # the name may be private
    assert read(asha, chat_id)["turns"][0]["pdf"] == {
        "pdf_id": pdf_id, "title": "Zebra", "pages": [5, 6],
    }  # fmt: skip
    ask(asha, "And then?", chat_id)
    assert seen_pages(model) == [["Page 5", "Page 6"], [], []]
    assert "own PDF" in model.seen[-1][0]
    # At most five pages at once, so the oldest ones make room.
    show(asha, pdf_id, [1, 2, 3, 4], chat_id)
    assert seen_pages(model)[0] == [] and len(seen_pages(model)[-1]) == 4
    assert "no longer see: 5, 6" in model.seen[-1][1][0].text
    data = asha.get("/privacy/export").json()
    questions = [one for chat in data["ai_chats"] for one in chat["questions"]]
    assert [one["pdf_pages_shown"] for one in questions] == [[], [5, 6], [], [1, 2, 3, 4]]
    assert questions[1]["pdf_shown"] == "Zebra"
    assert data["ai_permission"]["pdf_pages_agreed_at"]


def test_a_second_try_sees_the_pages_again(asha: TestClient, model: PretendModel) -> None:
    pdf_id = add_pdf(asha)
    asha.post("/chats/allow-pdf-pages")
    use(asha, AI(model=None, practice=True, monthly_limit=0))
    chat_id = show(asha, pdf_id, [2])[1]["chat_id"]
    use(asha, AI(model=model, practice=False, monthly_limit=100_000))
    for expected in ([["Page 2"]], [["Page 2"], [], []]):
        turn = read(asha, chat_id)["turns"][0]
        asha.post(f"/chats/{chat_id}/again", json={"turn_id": turn["id"]})
        assert seen_pages(model) == expected
        assert read(asha, chat_id)["turns"][0]["pdf"]["pages"] == [2]


def count_pages(engine: Engine) -> Any:
    with engine.connect() as connection:
        return connection.execute(text("SELECT count(*) FROM chat_pages")).scalar()


def test_pictures_go_when_the_pdf_or_the_chat_goes(
    asha: TestClient, model: PretendModel, engine: Engine
) -> None:
    asha.post("/chats/allow-pdf-pages")
    pdf_id = add_pdf(asha)
    chat_id = show(asha, pdf_id, [1, 2])[1]["chat_id"]
    assert count_pages(engine) == 2
    asha.post(f"/pdfs/{pdf_id}/delete")
    assert count_pages(engine) == 0
    turn = read(asha, chat_id)["turns"][0]
    assert turn["pdf"] is None and turn["answer"] == "An entrance exam."
    pdf_id = add_pdf(asha)
    show(asha, pdf_id, [1], chat_id)
    asha.post(f"/chats/{chat_id}/delete")
    assert count_pages(engine) == 0
    # A PDF deleted while the AI writes does not lose the answer.
    model.during = lambda: asha.post(f"/pdfs/{pdf_id}/delete")
    status, done = show(asha, pdf_id, [1])
    assert (status, done["type"], count_pages(engine)) == (200, "done", 0)


def test_wrong_pages_are_refused(
    asha: TestClient, model: PretendModel, make_member: MakeMember
) -> None:
    pdf_id = add_pdf(asha)
    asha.post("/chats/allow-pdf-pages")
    for pages in ([], [1, 1], [0], [1, 2, 3, 4, 5, 6]):
        assert show(asha, pdf_id, pages)[0] == 422, pages
    too_large = b64encode(b"\xff\xd8\xff" + bytes(2 * 1024 * 1024)).decode()
    for wrong in ("%%%", b64encode(b"%PDF-1.7").decode(), too_large, 5, "é"):
        page = {"page": 1, "picture": wrong}
        body = {"text": "Explain", "pdf": {"pdf_id": pdf_id, "pages": [page]}}
        assert asha.post("/chats/messages", json=body).status_code == 422
    ravi = make_member("ravi@example.com")
    ravi.post("/chats/turn-on")
    ravi.post("/chats/allow-pdf-pages")
    assert show(ravi, pdf_id, [1])[1]["code"] == "pdf_not_found"
    assert model.seen == []


def send_photos(
    client: TestClient, photos: list[object], chat_id: str | None = None, **more: Any
) -> tuple[int, Any]:
    body = {"text": "Help me", "chat_id": chat_id, "photos": photos} | more
    response = client.post("/chats/messages", json=body)
    if response.status_code != 200:
        return response.status_code, response.json()
    return 200, json.loads(response.text.splitlines()[-1])


PHOTO = b64encode(picture(9)).decode()


def test_photos_need_their_own_permission(asha: TestClient, model: PretendModel) -> None:
    asha.post("/chats/allow-pdf-pages")
    assert not home(asha)["agreed_to_photos"]
    status, problem = send_photos(asha, [PHOTO])
    assert (status, problem["code"]) == (403, "photos_not_agreed")
    asha.post("/chats/allow-photos")
    assert home(asha)["agreed_to_photos"]
    assert send_photos(asha, [PHOTO])[0] == 200
    asha.post("/chats/turn-off")
    assert asha.post("/chats/allow-photos").json()["code"] == "ai_not_agreed"
    asha.post("/chats/turn-on")
    assert not home(asha)["agreed_to_photos"]


def test_photos_are_sent_remembered_and_shown_only_to_their_owner(
    asha: TestClient, model: PretendModel, make_member: MakeMember, engine: Engine
) -> None:
    asha.post("/chats/allow-photos")
    chat_id = ask(asha)[1]
    assert "Photos from the student" not in model.seen[-1][0]
    send_photos(asha, [PHOTO, PHOTO], chat_id)
    assert seen_pages(model) == [[], [], ["Photo 1", "Photo 2"]]
    assert "Photos from the student" in model.seen[-1][0]
    assert "own PDF" not in model.seen[-1][0]
    send_photos(asha, [PHOTO] * 4, chat_id)
    assert seen_pages(model)[2] == [] and len(seen_pages(model)[-1]) == 4
    assert "photos here that you no longer see: 1, 2" in model.seen[-1][1][2].text

    turn = read(asha, chat_id)["turns"][1]
    assert (turn["photos"], turn["pdf"]) == ([1, 2], None)
    photo = asha.get(f"/chats/turns/{turn['id']}/photos/2")
    assert photo.content == picture(9)
    assert photo.headers["content-type"] == "image/jpeg"
    assert photo.headers["cache-control"] == "no-store"
    ravi = make_member("ravi@example.com")
    assert ravi.get(f"/chats/turns/{turn['id']}/photos/2").status_code == 404
    assert asha.get(f"/chats/turns/{turn['id']}/photos/3").status_code == 404
    data = asha.get("/privacy/export").json()
    assert [one["photos_shown"] for one in data["ai_chats"][0]["questions"]] == [0, 2, 4]
    asha.post(f"/chats/{chat_id}/delete")
    assert count_pages(engine) == 0


def test_wrong_photos_are_refused(asha: TestClient, model: PretendModel) -> None:
    asha.post("/chats/allow-photos")
    asha.post("/chats/allow-pdf-pages")
    for wrong in ([PHOTO] * 6, ["%%%"], [b64encode(b"<svg>").decode()], [5]):
        assert send_photos(asha, wrong)[0] == 422
    pdf = {"pdf_id": add_pdf(asha), "pages": [{"page": 1, "picture": PHOTO}]}
    assert send_photos(asha, [PHOTO], pdf=pdf)[0] == 422
    assert model.seen == []
