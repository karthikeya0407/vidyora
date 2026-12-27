"""The admission guides are complete, official, and never show an old date as a coming one."""

import json
from pathlib import Path

from vidyora.modules import careers
from vidyora.modules.admissions.service import all_guides
from vidyora.modules.exam_calendar.service import all_exams, listed

# The Government of India keeps its sites' documents on this s3waas.gov.in address.
OFFICIAL_ENDINGS = (".gov.in", ".nic.in", ".ac.in")


def test_every_guide_is_official_and_says_where_its_facts_come_from() -> None:
    guides = all_guides()
    assert len({one.id for one in guides}) == len(guides) == 8
    for one in guides:
        for link in (one.website, *(source.url for source in one.sources)):
            assert f".{link.split('/')[2]}".endswith(OFFICIAL_ENDINGS), link


def test_every_date_was_over_when_we_read_it() -> None:
    for one in all_guides():
        starts = [day.starts_on for day in one.dates]
        assert starts == sorted(starts), one.id
        assert all(day.starts_on <= (day.ends_on or day.starts_on) for day in one.dates), one.id
        assert all((day.ends_on or day.starts_on) < one.checked_on for day in one.dates), one.id
        # A guide without dates tells the student that we do not know them.
        assert one.dates or any("dates" in text.lower() for text in one.unknown), one.id


def test_every_exam_and_career_exists() -> None:
    file = Path(careers.__file__).with_name("careers.json")
    known = {one["slug"] for one in json.loads(file.read_bytes())["careers"]}
    exams = {one.id for one in all_exams()}
    for one in all_guides():
        assert set(one.careers) <= known, one.id
        assert set(one.exams) <= exams, one.id


def test_an_exam_points_to_the_guides_for_it() -> None:
    linked = {
        one.id: [link.id for link in one.admissions] for one in listed(all_guides()[0].checked_on)
    }
    assert linked["neet-ug"] == ["mcc", "aaccc"]
    assert linked["jee-advanced"] == ["josaa"]
    assert linked["ctet"] == []
