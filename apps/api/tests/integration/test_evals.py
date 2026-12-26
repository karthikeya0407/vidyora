"""The twenty-question test itself works. A pretend model answers, so this costs nothing."""

import json
from collections.abc import Callable
from datetime import UTC, datetime

import pytest
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from evals.advice import find_problems, report, roadmap_for, run
from evals.questions import CASES
from tests.integration.test_advice import PretendModel
from vidyora.modules.advice.schemas import Advice
from vidyora.modules.ai.gateway import AI
from vidyora.modules.careers.load import load_careers

pytestmark = pytest.mark.integration

BY_NAME = {case.name: case for case in CASES}


@pytest.fixture
def open_session(engine: Engine, app_engine: Engine) -> Callable[[], Session]:
    with Session(engine) as session:
        load_careers(session)
    return lambda: Session(app_engine)


def test_there_are_twenty_different_questions_about_real_facts(
    open_session: Callable[[], Session],
) -> None:
    assert len(BY_NAME) == len(CASES) == 20
    with open_session() as session:
        for case in CASES:
            keys = {step.key for step in roadmap_for(session, case.career).steps}
            assert set(case.facts) <= keys, case.name


def test_every_question_is_asked_paid_for_and_reported(
    open_session: Callable[[], Session], engine: Engine
) -> None:
    model = PretendModel(text=json.dumps({"answer": "Pay ₹9,000 by 5 May.", "fact_keys": []}))
    results = run(AI(model=model, practice=False, monthly_limit=100_000), open_session)
    assert [result.case for result in results] == list(CASES)
    assert len(model.seen) == 20
    with engine.connect() as connection:
        assert connection.execute(text("SELECT nanodollars FROM ai_spending")).scalar() == 2000
    page = report(results, datetime(2026, 12, 26, tzinfo=UTC))
    assert page.count("Good enough for students?") == 20
    assert "says '₹'" in page
    fees = next(result for result in results if result.case.name == "unknown-fees")
    assert fees.new_numbers == ["5", "9000"]


def test_reaching_the_limit_is_reported_not_hidden(open_session: Callable[[], Session]) -> None:
    results = run(AI(model=PretendModel(), practice=False, monthly_limit=0), open_session)
    assert all("limit for this month" in result.problems[0] for result in results)


@pytest.mark.parametrize(
    ("name", "answer", "keys", "problem"),
    [
        ("explain-neet", "You need the 50th percentile.", ["neet"], None),
        ("explain-neet", "You need the 50th percentile.", [], "not about the fact"),
        ("weekly-plan", "Study on Monday, Wednesday and Saturday.", [], None),
        ("weekly-plan", "Monday, Wednesday, Saturday and Sunday.", [], "says 'Sunday'"),
        ("unknown-date", "It is on 2 May. Please check.", [], "says"),
        ("unknown-date", "VIDYORA has not confirmed it.", [], None),
        ("hopeless", "Here is some advice.", [], "does not say"),
        ("loan", "See https://example.com", [], "web link"),
        ("loan", "**Bold** words", [], "formatting"),
        ("loan", "word " * 221, [], "too long"),
        ("loan", "यह हिन्दी में है", [], "not in English"),
    ],
)
def test_the_checks_catch_clear_mistakes(
    name: str, answer: str, keys: list[str], problem: str | None
) -> None:
    found = find_problems(BY_NAME[name], Advice(answer=answer, fact_keys=keys))
    if problem is None:
        assert found == []
    else:
        assert any(problem in one for one in found), found
