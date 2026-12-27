"""How answers become a level.

These are our own rules, not official ones. A level comes only from answers in finished tests:
nobody can type one in, and too few answers give no level.
"""

from typing import Literal

Level = Literal["starting", "growing", "strong"]

ENOUGH_ANSWERS = 20  # two short tests
GROWING_FROM = 0.6
STRONG_FROM = 0.8


def level_of(right: int, asked: int) -> Level | None:
    if asked < ENOUGH_ANSWERS:
        return None
    if right >= STRONG_FROM * asked:
        return "strong"
    return "growing" if right >= GROWING_FROM * asked else "starting"
