"""What fits into one day."""

from datetime import date
from fractions import Fraction

import pytest

from vidyora.modules.planner.rules import (
    Idea,
    choose,
    is_too_much,
    lighten,
    next_study_day,
    practice_share,
)


def ideas(name: str, count: int, minutes: int) -> list[Idea]:
    return [Idea(f"{name}{number}", "", "", "", minutes) for number in range(count)]


@pytest.mark.parametrize("minutes", [5, 15, 30, 45, 60, 120, 180, 240, 360, 960])
@pytest.mark.parametrize("practice", [0, 1, 5])
@pytest.mark.parametrize("study", [0, 1, 9])
def test_a_day_is_never_too_full(minutes: int, practice: int, study: int) -> None:
    chosen = choose(
        minutes, ideas("p", practice, 15), ideas("s", study, 45), Idea("e", "", "", "", 75)
    )
    assert sum(idea.minutes for idea in chosen) <= minutes
    assert all(idea.minutes >= 15 for idea in chosen)
    assert sum(idea.ref.startswith("s") for idea in chosen) <= 4
    if minutes >= 15 and practice + study:
        assert chosen
    if minutes >= 30 and practice and study:
        assert {idea.ref[0] for idea in chosen} >= ({"p", "s"} if minutes != 75 else set())


def test_study_time_is_shared_out() -> None:
    study = ideas("s", 5, 45)
    assert [idea.minutes for idea in choose(60, [], study)] == [30, 30]
    assert [idea.minutes for idea in choose(60, ideas("p", 5, 15), study)] == [15, 15, 30]
    assert [idea.minutes for idea in choose(360, [], study)] == [45] * 4
    # The time that a short task leaves goes to the next one.
    assert [idea.minutes for idea in choose(60, [], [*ideas("x", 1, 15), *study])] == [15, 45]


def test_very_short_days_take_turns() -> None:
    practice, study = ideas("p", 1, 15), ideas("s", 1, 45)
    assert [idea.ref for idea in choose(15, practice, study)] == ["p0"]
    after = choose(15, practice, study, practised_last_time=True)
    assert [idea.ref for idea in after] == ["s0"]


def test_days_get_lighter_only_after_three_days_that_were_too_full() -> None:
    assert is_too_much([60, 60, 60], [30, 30, 0])
    assert not is_too_much([60, 60, 60], [30, 30, 30])
    assert not is_too_much([60, 60], [0, 0])
    assert [lighten(minutes) for minutes in (15, 30, 60, 120)] == [15, 20, 40, 80]


def test_the_next_study_day_skips_rest_days() -> None:
    saturday = date(2026, 12, 26)
    assert next_study_day(saturday, [1, 3]) == date(2026, 12, 28)
    assert next_study_day(saturday, [6]) == date(2027, 1, 2)


def test_what_comes_first_changes_the_shares_but_not_the_total() -> None:
    practice, study = ideas("p", 9, 15), ideas("s", 9, 45)
    shares = {}
    for first in ("goal", "weak", "reading", None):
        chosen = choose(180, practice, study, for_practice=practice_share(first, None))
        assert sum(idea.minutes for idea in chosen) <= 180
        shares[first] = sum(idea.minutes for idea in chosen if idea.ref.startswith("p"))
    assert shares == {"goal": 60, "reading": 60, None: 90, "weak": 120}


def test_practice_gets_more_room_in_the_last_month_before_an_exam() -> None:
    assert practice_share(None, 31) == practice_share(None, None) == Fraction(1, 2)
    assert practice_share(None, 30) == Fraction(2, 3)
    assert practice_share("goal", 5) == Fraction(1, 3)
