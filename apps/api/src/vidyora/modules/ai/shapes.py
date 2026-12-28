"""What VIDYORA expects from any AI company."""

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Literal, Protocol


@dataclass(frozen=True)
class Picture:
    kind: Literal["Page", "Photo"]
    number: int
    jpeg: bytes

    @property
    def name(self) -> str:
        """What the AI should call it, such as "Page 5"."""
        return f"{self.kind} {self.number}"


@dataclass(frozen=True)
class Turn:
    role: Literal["user", "assistant"]
    text: str
    pictures: tuple[Picture, ...] = ()  # only a student can show pictures


@dataclass(frozen=True)
class Reply:
    """How an answer ended, sent after its last word."""

    ending: Literal["finished", "too_long", "declined", "broken"]
    cost: int  # in billionths of a US dollar
    input_tokens: int
    output_tokens: int


class ModelFailed(Exception):
    """The answer did not arrive. It may still have cost something."""

    def __init__(self, reason: str, may_have_cost: bool) -> None:
        super().__init__(reason)
        self.may_have_cost = may_have_cost


class Model(Protocol):
    def most_it_can_cost(self, instructions: str, turns: list[Turn]) -> int: ...

    def write(self, instructions: str, turns: list[Turn]) -> Iterator[str | Reply]:
        """Gives the answer piece by piece, and a Reply at the very end."""
        ...
