"""Practice tests: fair questions, hidden answers, a real clock and honest results."""

from collections import Counter
from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from vidyora.modules.practice import service
from vidyora.modules.practice.questions import questions, subjects

pytestmark = pytest.mark.integration

MakeMember = Callable[[str], TestClient]


@pytest.fixture
def asha(make_member: MakeMember) -> TestClient:
    return make_member("asha@example.com")


def started(client: TestClient, subject: str = "maths", timed: bool = True) -> str:
    response = client.post("/practice/tests", json={"subject": subject, "timed": timed})
    assert response.status_code == 201, response.text
    return f"/practice/tests/{response.json()['id']}"


def give(client: TestClient, test: str, question: str, choice: int | None) -> Any:
    return client.put(f"{test}/answer", json={"question": question, "choice": choice})


def take(client: TestClient, right: Callable[[Any], bool], subject: str = "maths") -> str:
    """Answers every question, correctly or not, and finishes."""
    test = started(client, subject)
    for one in client.get(test).json()["questions"]:
        answer = questions()[one["id"]].answer
        choice = answer if right(one) else (answer + 1) % 4
        assert give(client, test, one["id"], choice).status_code == 204
    assert client.post(f"{test}/finish").status_code == 204
    return test


def run_out_of_time(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(text("UPDATE practice_tests SET ends_at = now() - interval '1 second'"))


def test_every_subject_has_enough_questions() -> None:
    assert len(questions()) == sum(len(subject.questions) for subject in subjects().values())
    for subject in subjects().values():
        topics = Counter(one.topic for one in subject.questions if not one.retired)
        assert len(topics) >= 3
        assert min(topics.values()) >= 5
        for one in subject.questions:
            assert one.why, one.id
            assert not {"<", ">"} & set(one.question + one.why + "".join(one.options))


def test_a_test_covers_every_topic_and_hides_the_answers(asha: TestClient) -> None:
    test = started(asha)
    data = asha.get(test).json()
    assert len({one["id"] for one in data["questions"]}) == service.QUESTIONS
    counts = Counter(one["topic"] for one in data["questions"])
    assert sorted(counts.values()) == [2, 2, 3, 3]
    assert 590 <= data["seconds_left"] <= 600
    assert data["right"] is None
    assert all(one["answer"] is None and one["why"] is None for one in data["questions"])


def test_answers_can_change_until_the_end(asha: TestClient) -> None:
    test = started(asha)
    first, second = (one["id"] for one in asha.get(test).json()["questions"][:2])
    for choice in [0, 3]:
        assert give(asha, test, first, choice).status_code == 204
    give(asha, test, second, 1)
    give(asha, test, second, None)
    chosen = {one["id"]: one["chosen"] for one in asha.get(test).json()["questions"]}
    assert (chosen[first], chosen[second]) == (3, None)
    assert give(asha, test, "english-spelling-1", 0).json()["code"] == "no_such_question"
    assert give(asha, test, first, 4).status_code == 422

    assert asha.post(f"{test}/finish").status_code == 204
    assert asha.post(f"{test}/finish").status_code == 204
    late = give(asha, test, first, 0)
    assert (late.status_code, late.json()["code"]) == (409, "test_finished")


def test_results_show_the_answers_and_the_weak_topics(asha: TestClient) -> None:
    test = take(asha, lambda one: one["topic"] != "Percentages")
    result = asha.get(test).json()
    percentages = sum(one["topic"] == "Percentages" for one in result["questions"])
    assert result["finished"]
    assert result["right"] == 10 - percentages
    assert all(one["why"] and one["answer"] is not None for one in result["questions"])

    take(asha, lambda one: one["topic"] != "Percentages")
    home = asha.get("/practice").json()
    assert [past["total"] for past in home["past"]] == [10, 10]
    topics = {one["name"]: one for one in home["subjects"][0]["topics"]}
    assert [name for name, one in topics.items() if one["weak"]] == ["Percentages"]
    assert topics["Percentages"]["right"] == 0
    # Another subject is judged by itself.
    assert all(one["asked"] == 0 for one in home["subjects"][1]["topics"])


def test_a_few_answers_are_not_enough_to_call_a_topic_weak(asha: TestClient) -> None:
    take(asha, lambda one: False)
    topics = asha.get("/practice").json()["subjects"][0]["topics"]
    assert all(one["weak"] == (one["asked"] >= 3) for one in topics)
    assert not all(one["weak"] for one in topics)


def test_old_mistakes_stop_counting(asha: TestClient) -> None:
    take(asha, lambda one: False)
    for _ in range(service.RECENT_TESTS):
        take(asha, lambda one: True)
    topics = asha.get("/practice").json()["subjects"][0]["topics"]
    assert all(one["right"] == one["asked"] for one in topics)


def test_new_questions_come_before_old_ones(asha: TestClient) -> None:
    first = {one["id"] for one in asha.get(take(asha, bool)).json()["questions"]}
    second = {one["id"] for one in asha.get(take(asha, bool)).json()["questions"]}
    assert not first & second


def test_only_one_test_is_open_at_a_time(asha: TestClient) -> None:
    test = started(asha)
    assert started(asha, "english") == test
    assert asha.get("/practice").json()["open"]["subject"] == "Maths"
    asha.post(f"{test}/finish")
    assert asha.get("/practice").json()["open"] is None
    assert started(asha, "english") != test


def test_time_runs_out_even_if_nobody_is_looking(asha: TestClient, engine: Engine) -> None:
    test = started(asha)
    question = asha.get(test).json()["questions"][0]["id"]
    give(asha, test, question, questions()[question].answer)
    run_out_of_time(engine)
    assert give(asha, test, question, 0).json()["code"] == "test_finished"
    home = asha.get("/practice").json()
    assert (home["open"], home["past"][0]["right"]) == (None, 1)
    assert asha.get(test).json()["finished"]
    assert started(asha) != test


def test_a_test_can_have_no_clock(asha: TestClient, engine: Engine) -> None:
    test = started(asha, timed=False)
    data = asha.get(test).json()
    assert (data["seconds_left"], data["finished"]) == (None, False)
    assert give(asha, test, data["questions"][0]["id"], 0).status_code == 204


def test_nobody_else_can_see_or_change_a_test(asha: TestClient, make_member: MakeMember) -> None:
    test = started(asha)
    question = asha.get(test).json()["questions"][0]["id"]
    ravi = make_member("ravi@example.com")
    assert ravi.get(test).status_code == 404
    assert give(ravi, test, question, 0).status_code == 404
    assert ravi.post(f"{test}/finish").status_code == 404
    assert ravi.get("/practice").json()["open"] is None
    assert not asha.get(test).json()["finished"]


def test_the_database_itself_hides_other_students_tests(
    asha: TestClient, app_engine: Engine
) -> None:
    started(asha)
    with app_engine.connect() as connection:
        assert connection.execute(text("SELECT count(*) FROM practice_tests")).scalar_one() == 0


def test_unknown_subjects_and_visitors(asha: TestClient, client: TestClient) -> None:
    assert asha.post("/practice/tests", json={"subject": "magic"}).status_code == 404
    assert client.get("/practice").status_code == 401
    assert client.post("/practice/tests", json={"subject": "maths"}).status_code == 401


def test_tests_are_in_the_download(asha: TestClient) -> None:
    take(asha, lambda one: True)
    record = asha.get("/privacy/export").json()["practice_tests"][0]
    assert (record["subject"], record["right"]) == ("Maths", 10)
    assert record["answers"][0]["question"]
    assert record["answers"][0]["your_answer"]
