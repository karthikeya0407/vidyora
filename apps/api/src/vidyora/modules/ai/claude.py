"""Talks to Claude. To change to another AI company, replace this file."""

import anthropic
import httpx2
from anthropic.types import AssistantMessageParam, MessageParam, UserMessageParam
from pydantic import BaseModel

from vidyora.modules.ai.shapes import ModelFailed, Reply, Turn

MODEL = "claude-haiku-5-5"
# Billionths of a US dollar for each token, for prompts up to 100,000 tokens. Checked on
# 26 December 2026: https://platform.claude.com/docs/en/about-claude/pricing
INPUT_PRICE = 100
OUTPUT_PRICE = 500
LONGEST_REPLY = 3000  # tokens, including the AI's thinking
TRIES = 2
# The website stops waiting after 30 seconds, so both tries must fit within that.
SECONDS_PER_TRY = 13.0


class Claude:
    def __init__(self, api_key: str, transport: httpx2.BaseTransport | None = None) -> None:
        self._client = anthropic.Anthropic(
            api_key=api_key,
            timeout=SECONDS_PER_TRY,
            max_retries=TRIES - 1,
            http_client=anthropic.DefaultHttpxClient(transport=transport) if transport else None,
        )

    def most_it_can_cost(self, instructions: str, turns: list[Turn]) -> int:
        # A token is never shorter than one byte. The extra covers the answer's shape.
        text = instructions + "".join(turn.text for turn in turns)
        most_input = len(text.encode()) + 2000
        return TRIES * (most_input * INPUT_PRICE + LONGEST_REPLY * OUTPUT_PRICE)

    def cost(self, reply: Reply) -> int:
        return reply.input_tokens * INPUT_PRICE + reply.output_tokens * OUTPUT_PRICE

    def reply(self, instructions: str, turns: list[Turn], shape: type[BaseModel]) -> Reply:
        messages: list[MessageParam] = [
            UserMessageParam(role="user", content=turn.text)
            if turn.role == "user"
            else AssistantMessageParam(role="assistant", content=turn.text)
            for turn in turns
        ]
        try:
            message = self._client.messages.create(
                model=MODEL,
                max_tokens=LONGEST_REPLY,
                system=instructions,
                messages=messages,
                thinking={"type": "adaptive"},
                output_config={
                    "effort": "low",
                    "format": {"type": "json_schema", "schema": anthropic.transform_schema(shape)},
                },
            )
        except anthropic.APIStatusError as error:
            # Claude answered with an error, so nothing was written and nothing is charged.
            raise ModelFailed(f"status {error.status_code}", may_have_cost=False) from None
        except anthropic.APIError as error:
            raise ModelFailed(type(error).__name__, may_have_cost=True) from None
        finished = message.stop_reason == "end_turn"
        return Reply(
            text="".join(part.text for part in message.content if part.type == "text")
            if finished
            else "",
            input_tokens=message.usage.input_tokens,
            output_tokens=message.usage.output_tokens,
            declined=message.stop_reason == "refusal",
        )
