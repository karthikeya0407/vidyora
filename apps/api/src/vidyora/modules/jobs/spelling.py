"""Forgives small typing mistakes in a search, such as "enginner"."""

import re
from collections.abc import Iterable
from difflib import get_close_matches

SHORTEST = 4  # Shorter words, such as "ias" and "nda", are too easy to mistake for others.


def words_in(names: Iterable[str]) -> set[str]:
    return {word for name in names for word in re.findall(r"[^\W\d_]+", name.lower())}


def correct(query: str, known: set[str]) -> str | None:
    """The search with its unknown words replaced by close known ones, or None if none are close."""
    typed = query.lower().split()
    fixed = [_closest(word, known) for word in typed]
    return " ".join(fixed) if fixed != typed else None


def _closest(word: str, known: set[str]) -> str:
    if len(word) < SHORTEST or any(other.startswith(word) for other in known):
        return word
    # People rarely get the first letter wrong, and this keeps the comparison quick.
    near = sorted(w for w in known if w[0] == word[0] and abs(len(w) - len(word)) <= 2)
    return next(iter(get_close_matches(word, near, n=1, cutoff=0.8)), word)
