"""The AI ends an answer with the official facts it used: <facts>doctor/neet</facts>.

Students never see that line. We check the names and show the real facts instead.
"""

import re

OPENING = "<facts>"


class FactsFilter:
    """Holds back the tag while the answer arrives in small pieces."""

    def __init__(self) -> None:
        self._held = ""

    def add(self, piece: str) -> str:
        """Returns what is safe to show now."""
        self._held += piece
        start = self._held.find(OPENING)
        if start == -1:
            # The end may be the first letters of the tag, so keep that part for later.
            start = len(self._held)
            for size in range(1, len(OPENING)):
                if self._held.endswith(OPENING[:size]):
                    start = len(self._held) - size
        shown, self._held = self._held[:start], self._held[start:]
        return shown

    def finish(self) -> tuple[str, list[str]]:
        """Returns the last words, if any, and the names of the facts."""
        if not self._held.startswith(OPENING):
            return self._held, []
        inside = self._held.removeprefix(OPENING).split("</facts>")[0]
        return "", re.findall(r"[a-z0-9-]+/[a-z0-9-]+", inside)
