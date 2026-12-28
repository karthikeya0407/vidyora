"""Our projects are complete, and every career has some."""

import json
from pathlib import Path

from vidyora.modules import careers
from vidyora.modules.projects.service import FILE, all_projects


def test_every_project_is_different_and_complete() -> None:
    projects = all_projects()
    assert len(json.loads(FILE.read_bytes())) == len(projects) == 34
    assert len({one.title for one in projects.values()}) == 34
    for one in projects.values():
        keys = [step.key for step in one.steps]
        assert len(set(keys)) == len(keys), one.id
        assert len(one.checks) == 3, one.id


def test_every_career_has_at_least_two() -> None:
    file = Path(careers.__file__).with_name("careers.json")
    known = {one["slug"] for one in json.loads(file.read_bytes())["careers"]}
    named = [career for one in all_projects().values() for career in one.careers]
    assert set(named) == known
    assert min(named.count(career) for career in known) >= 2


def test_risky_projects_have_a_warning() -> None:
    risky = {
        "battery-torch", "energy-check", "exact-recipe", "medicine-label", "health-poster",
        "fitness-log", "one-good-lesson", "reading-group", "road-safety-count", "local-problem",
        "bicycle-service", "animal-diary", "good-survey", "right-in-plain-words",
    }  # fmt: skip
    assert all(all_projects()[one].careful for one in risky)
