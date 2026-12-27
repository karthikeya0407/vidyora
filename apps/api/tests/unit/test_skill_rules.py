"""A level needs enough answers, and its borders are exact."""

import pytest

from vidyora.modules.skills.rules import level_of


@pytest.mark.parametrize(
    ("right", "asked", "level"),
    [
        (0, 0, None),
        (19, 19, None),
        (20, 20, "strong"),
        (16, 20, "strong"),
        (15, 20, "growing"),
        (12, 20, "growing"),
        (11, 20, "starting"),
        (0, 20, "starting"),
    ],
)
def test_levels(right: int, asked: int, level: str | None) -> None:
    assert level_of(right, asked) == level
