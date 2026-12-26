"""What we send to Claude and how we read its replies. A pretend internet answers."""

import json
from collections.abc import Callable
from typing import Any

import httpx2
import pytest

from vidyora.core.settings import Settings
from vidyora.modules.advice.schemas import Advice
from vidyora.modules.ai import gateway
from vidyora.modules.ai.claude import SECONDS_PER_TRY, TRIES, Claude
from vidyora.modules.ai.shapes import ModelFailed, Reply, Turn

GOOD = '{"answer": "Hello", "fact_keys": []}'
Handler = Callable[[httpx2.Request], httpx2.Response]


def claude(handler: Handler) -> Claude:
    return Claude("test-key", transport=httpx2.MockTransport(handler))


def message(stop_reason: str = "end_turn", text: str = GOOD) -> httpx2.Response:
    body = {
        "id": "msg_1",
        "type": "message",
        "role": "assistant",
        "model": "claude-haiku-5-5",
        "content": [
            {"type": "thinking", "thinking": "", "signature": "x"},
            {"type": "text", "text": text},
        ],
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "usage": {"input_tokens": 1000, "output_tokens": 200},
    }
    return httpx2.Response(200, json=body)


def ask(handler: Handler) -> Reply:
    return claude(handler).reply("Rules", [Turn("user", "Hi")], Advice)


def test_the_request_and_the_reply() -> None:
    sent: list[Any] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        sent.append(
            (request.url.host, request.headers["authorization"], json.loads(request.content))
        )
        return message()

    reply = ask(handler)
    host, key, body = sent[0]
    assert (host, key) == ("api.anthropic.com", "Bearer test-key")
    assert body["model"] == "claude-haiku-5-5"
    assert body["system"] == "Rules"
    assert body["messages"] == [{"role": "user", "content": "Hi"}]
    assert body["output_config"]["format"]["schema"]["required"] == ["answer", "fact_keys"]
    assert "metadata" not in body  # nothing that identifies a student
    assert Advice.model_validate_json(reply.text).answer == "Hello"
    # 1,000 x $0.10 and 200 x $0.50 for each million tokens is $0.0002.
    assert claude(handler).cost(reply) == 200_000


@pytest.mark.parametrize("reason", ["max_tokens", "refusal", "schema_enforcement_failed"])
def test_unfinished_replies_have_no_text(reason: str) -> None:
    reply = ask(lambda _: message(reason, "half an ans"))
    assert (reply.text, reply.declined) == ("", reason == "refusal")
    assert reply.output_tokens == 200


def test_a_wrong_key_costs_nothing_and_is_not_repeated_in_the_error() -> None:
    error = {"type": "error", "error": {"type": "authentication_error", "message": "test-key"}}
    with pytest.raises(ModelFailed) as caught:
        ask(lambda _: httpx2.Response(401, json=error))
    assert str(caught.value) == "status 401"
    assert not caught.value.may_have_cost


def test_a_lost_connection_is_tried_twice_and_may_have_cost() -> None:
    tries = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        tries.append(1)
        raise httpx2.ReadTimeout("slow", request=request)

    with pytest.raises(ModelFailed) as caught:
        ask(handler)
    assert caught.value.may_have_cost
    assert len(tries) == TRIES
    assert SECONDS_PER_TRY * TRIES < 28  # the website gives up after 30


def test_the_most_it_can_cost_covers_any_language() -> None:
    model = claude(lambda _: message())
    hindi = model.most_it_can_cost("", [Turn("user", "नमस्ते" * 100)])
    assert hindi > model.most_it_can_cost("", [Turn("user", "hello!" * 100)])
    assert hindi < 10_000_000  # one cent


@pytest.mark.parametrize(
    ("environment", "key", "practice", "available"),
    [
        ("development", "", True, True),
        ("development", "k", False, True),
        ("production", "", False, False),
        ("production", "k", False, True),
    ],
)
def test_practice_answers_never_reach_production(
    monkeypatch: pytest.MonkeyPatch, environment: str, key: str, practice: bool, available: bool
) -> None:
    settings = Settings.model_validate(
        {
            "environment": environment,
            "postgres_user": "u",
            "postgres_password": "p",
            "postgres_db": "d",
            "public_url": "https://vidyora.example",
            "smtp_username": "u",
            "ai_api_key": key,
        }
    )
    monkeypatch.setattr(gateway, "get_settings", lambda: settings)
    ai = gateway.get_ai.__wrapped__()
    assert (ai.practice, ai.available) == (practice, available)
    assert ai.monthly_limit == 5_000_000_000
