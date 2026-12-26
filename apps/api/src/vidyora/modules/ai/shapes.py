"""What VIDYORA expects from any AI company."""

from dataclasses import dataclass
from typing import Literal, Protocol

from pydantic import BaseModel


@dataclass(frozen=True)
class Turn:
    role: Literal["user", "assistant"]
    text: str


@dataclass(frozen=True)
class Reply:
    """The text is empty if the AI declined or did not finish."""

    text: str
    input_tokens: int
    output_tokens: int
    declined: bool = False


class ModelFailed(Exception):
    """No reply came back. It may still have cost something if we stopped waiting."""

    def __init__(self, reason: str, may_have_cost: bool) -> None:
        super().__init__(reason)
        self.may_have_cost = may_have_cost


class Model(Protocol):
    def most_it_can_cost(self, instructions: str, turns: list[Turn]) -> int: ...

    def cost(self, reply: Reply) -> int: ...

    def reply(self, instructions: str, turns: list[Turn], shape: type[BaseModel]) -> Reply: ...
