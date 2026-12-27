"""The exams file is complete, and what a student can do follows from its dates."""

import json
from datetime import date
from pathlib import Path

from vidyora.modules import careers
from vidyora.modules.exam_calendar.service import all_exams, listed

CHECKED = date(2026, 12, 26)
OFFICIAL_ENDINGS = (".gov.in", ".nic.in", ".ac.in", ".icai.org", ".edu", ".ibps.in", ".nata.in")
OTHER_OFFICIAL = ("iiseradmission.in", "www.allindiabarexamination.com")


def states(today: date) -> dict[str, str]:
    return {one.id: one.state for one in listed(today)}


def test_every_exam_is_whole_and_from_an_official_website() -> None:
    everything = all_exams()
    assert len({one.id for one in everything}) == len(everything) == 36
    for one in everything:
        for link in (one.website, one.source):
            host = link.split("/")[2]
            assert f".{host}".endswith(OFFICIAL_ENDINGS) or host in OTHER_OFFICIAL, one.id
        assert one.checked_on >= CHECKED, one.id
        known = [one.opens_on, one.closes_on, one.late_until, one.starts_on, one.ends_on]
        dates = [day for day in known if day]
        assert dates == sorted(dates), one.id


def test_every_career_exists() -> None:
    file = Path(careers.__file__).with_name("careers.json")
    known = {one["slug"] for one in json.loads(file.read_bytes())["careers"]}
    assert {slug for one in all_exams() for slug in one.careers} <= known


def test_what_a_student_can_do_changes_with_the_day() -> None:
    assert states(date(2027, 1, 4))["jee-main-2"] == "later"
    assert states(date(2027, 1, 5))["jee-main-2"] == "open"
    assert states(date(2027, 2, 7))["jee-main-2"] == "open"  # the last day with a late fee
    assert states(date(2027, 2, 8))["jee-main-2"] == "closed"
    assert states(date(2027, 4, 7))["jee-main-2"] == "closed"  # the last exam day
    assert states(date(2027, 4, 8))["jee-main-2"] == "over"


def test_a_missing_date_is_not_guessed() -> None:
    now = states(CHECKED)
    assert now["neet-ug"] == "waiting"
    assert now["jee-advanced"] == "later"
    assert now["nda-1"] == "closed"


def test_what_needs_action_comes_first() -> None:
    found = listed(CHECKED)
    assert [one.id for one in found][:3] == ["cmat", "cuet-pg", "jee-main-2"]
    kinds = [one.state for one in found]
    assert kinds == sorted(kinds, key=["open", "later", "closed", "waiting", "over"].index)
    exam_days = [one.starts_on for one in found if one.state == "closed" and one.starts_on]
    assert exam_days == sorted(exam_days)
