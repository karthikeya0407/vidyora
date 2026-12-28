"""Talks to Claude. To change to another AI company, replace this file."""

from base64 import b64encode
from collections.abc import Iterator, Sequence
from typing import Any

import anthropic
import httpx2
from anthropic.types.beta import BetaContentBlockParam, BetaMessage, BetaMessageParam

from vidyora.modules.ai.shapes import ModelFailed, Reply, Turn

MODEL = "claude-sonnet-5-6"
# Billionths of a US dollar for each token. Checked on 26 December 2026:
# https://platform.claude.com/docs/en/about-claude/pricing
INPUT_PRICE = 2_000
OUTPUT_PRICE = 10_000
# Claude remembers the start of a chat for five minutes. Storing costs a little more, and
# reading it again costs far less.
STORE_PRICE = 2_500
REMEMBERED_PRICE = 100

# Claude makes larger pictures smaller first, so none can cost more tokens than this:
# https://platform.claude.com/docs/en/build-with-claude/vision
LARGEST_PICTURE = 4_784
LONGEST_ANSWER = 8_000  # tokens, including the AI's thinking
TRIES = 2
SILENCE = 60.0  # seconds without any news before we give up


class Claude:
    def __init__(self, api_key: str, transport: httpx2.BaseTransport | None = None) -> None:
        self._client = anthropic.Anthropic(
            api_key=api_key,
            timeout=SILENCE,
            max_retries=TRIES - 1,
            http_client=anthropic.DefaultHttpxClient(transport=transport) if transport else None,
        )

    def most_it_can_cost(self, instructions: str, turns: list[Turn]) -> int:
        # A token is never shorter than one byte.
        pictures = [picture for turn in turns for picture in turn.pictures]
        words = [instructions, *(turn.text for turn in turns), *(one.name for one in pictures)]
        most_input = len("".join(words).encode()) + len(pictures) * LARGEST_PICTURE + 1_000
        return TRIES * (most_input * STORE_PRICE + LONGEST_ANSWER * OUTPUT_PRICE)

    def write(self, instructions: str, turns: list[Turn]) -> Iterator[str | Reply]:
        messages: list[BetaMessageParam] = [
            {"role": "user", "content": _content(turn)}
            if turn.role == "user"
            else {"role": "assistant", "content": turn.text}
            for turn in turns
        ]
        started = False
        try:
            with self._client.beta.messages.stream(
                model=MODEL,
                max_tokens=LONGEST_ANSWER,
                system=[
                    {"type": "text", "text": instructions, "cache_control": {"type": "ephemeral"}}
                ],
                messages=messages,
                cache_control={"type": "ephemeral"},
                thinking={"type": "adaptive"},
                output_config={"effort": "medium"},
                # If a safety check wrongly declines a question, Claude's own backup model tries.
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
            ) as stream:
                started = True
                yield from stream.text_stream
                message = stream.get_final_message()
        except anthropic.APIStatusError as error:
            # Refused before the first word means nothing was charged.
            raise ModelFailed(f"status {error.status_code}", may_have_cost=started) from None
        except (anthropic.APIError, httpx2.HTTPError) as error:
            raise ModelFailed(type(error).__name__, may_have_cost=True) from None
        yield _reply(message)


def _content(turn: Turn) -> str | list[BetaContentBlockParam]:
    """Pictures come before the words, because Claude reads them better that way."""
    if not turn.pictures:
        return turn.text
    content: list[BetaContentBlockParam] = []
    for picture in turn.pictures:
        content += [
            {"type": "text", "text": f"{picture.name}:"},
            {
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": "image/jpeg",
                    "data": b64encode(picture.jpeg).decode(),
                },
            },
        ]
    return [*content, {"type": "text", "text": turn.text}]


def _reply(message: BetaMessage) -> Reply:
    cost = input_tokens = output_tokens = 0
    # Each entry is one model's attempt. Without entries, the totals are the only attempt.
    attempts: Sequence[Any] = message.usage.iterations or [message.usage]
    for used in attempts:
        stored = used.cache_creation_input_tokens or 0
        remembered = used.cache_read_input_tokens or 0
        input_tokens += used.input_tokens + stored + remembered
        output_tokens += used.output_tokens
        cost += (
            used.input_tokens * INPUT_PRICE
            + stored * STORE_PRICE
            + remembered * REMEMBERED_PRICE
            + used.output_tokens * OUTPUT_PRICE
        )
    match message.stop_reason:
        case "end_turn":
            return Reply("finished", cost, input_tokens, output_tokens)
        case "max_tokens":
            return Reply("too_long", cost, input_tokens, output_tokens)
        case "refusal":
            return Reply("declined", cost, input_tokens, output_tokens)
        case _:
            return Reply("broken", cost, input_tokens, output_tokens)
