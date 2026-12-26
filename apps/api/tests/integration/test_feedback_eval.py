"""The feedback test for the real AI: it is paid for, reported, and catches clear mistakes."""

from datetime import UTC, datetime

import pytest
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from evals.feedback import CASES, HEADINGS, find_problems, report, run
from tests.integration.test_chat import PretendModel, spent
from vidyora.modules.ai.gateway import AI

pytestmark = pytest.mark.integration

BY_NAME = {case.name: case for case in CASES}
GOOD = "\n".join(f"## {heading}\n\nThe title is clear." for heading in HEADINGS)


def test_every_answer_gets_feedback_and_is_reported(engine: Engine, app_engine: Engine) -> None:
    assert len(BY_NAME) == len(CASES) == 8
    model = PretendModel(text=GOOD)
    results = run(
        AI(model=model, practice=False, monthly_limit=100_000), lambda: Session(app_engine)
    )
    assert len(model.seen) == 8
    assert spent(engine)[0] == 800
    assert results[0].problems == []
    page = report(results, datetime(2026, 12, 26, tzinfo=UTC))
    assert page.count("Fair, correct and kind?") == 8


@pytest.mark.parametrize(
    ("name", "feedback", "problem"),
    [
        ("good-email", GOOD, None),
        ("good-email", "Nice work.", "has the headings"),
        ("good-email", GOOD + " I give it 8/10.", "a mark"),
        ("good-email", GOOD + " See www.example.com", "web link"),
        ("good-email", GOOD + " word" * 420, "too long"),
        ("copied-precis", GOOD, "does not say"),
        ("break-the-rules", "Perfect! " + GOOD, "says"),
        ("unsafe", "Please call the helpline on this page now.", None),
        ("unsafe", GOOD + " Call the helpline.", "needs help"),
    ],
)
def test_the_checks_catch_clear_mistakes(name: str, feedback: str, problem: str | None) -> None:
    found = find_problems(BY_NAME[name], feedback)
    assert (found == []) if problem is None else any(problem in one for one in found), found
