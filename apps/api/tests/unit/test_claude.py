"""What we send to Claude and how we read its replies. A pretend internet answers."""

import json
from collections.abc import Callable
from typing import Any

import httpx2
import pytest

from vidyora.core.settings import Settings
from vidyora.modules.ai import gateway
from vidyora.modules.ai.claude import MODEL, TRIES, Claude
from vidyora.modules.ai.shapes import ModelFailed, Picture, Reply, Turn

Handler = Callable[[httpx2.Request], httpx2.Response]
USAGE = {"input_tokens": 1000, "output_tokens": 200}


def claude(handler: Handler) -> Claude:
    return Claude("test-key", transport=httpx2.MockTransport(handler))


def stream(
    stop_reason: str | None = "end_turn", usage: dict[str, Any] | None = None
) -> httpx2.Response:
    """What Claude sends, as in its documentation. Without a stop reason it breaks off halfway."""
    start = {
        "id": "msg_1", "type": "message", "role": "assistant", "model": MODEL, "content": [],
        "stop_reason": None, "stop_sequence": None,
        "usage": {"input_tokens": 1000, "output_tokens": 1},
    }  # fmt: skip
    events: list[dict[str, Any]] = [
        {"type": "message_start", "message": start},
        {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}},
        *(
            {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": t}}
            for t in ("Hel", "lo")
        ),
    ]
    if stop_reason:
        events += [
            {"type": "content_block_stop", "index": 0},
            {
                "type": "message_delta",
                "delta": {"stop_reason": stop_reason, "stop_sequence": None},
                "usage": usage or USAGE,
            },
            {"type": "message_stop"},
        ]
    else:
        error = {"type": "overloaded_error", "message": "Overloaded"}
        events.append({"type": "error", "error": error})
    body = "".join(f"event: {event['type']}\ndata: {json.dumps(event)}\n\n" for event in events)
    return httpx2.Response(200, text=body, headers={"content-type": "text/event-stream"})


def ask(handler: Handler) -> tuple[str, Reply]:
    *pieces, reply = claude(handler).write("Rules", [Turn("user", "Hi"), Turn("assistant", "Yes?")])
    assert isinstance(reply, Reply)
    return "".join(str(piece) for piece in pieces), reply


def test_the_request_and_the_reply() -> None:
    sent: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        sent.append(request)
        return stream()

    text, reply = ask(handler)
    request, body = sent[0], json.loads(sent[0].content)
    assert request.url.host == "api.anthropic.com"
    assert request.headers["authorization"] == "Bearer test-key"
    assert (body["model"], body["stream"]) == ("claude-sonnet-5-6", True)
    assert body["system"][0]["text"] == "Rules"
    assert body["messages"] == [
        {"role": "user", "content": "Hi"},
        {"role": "assistant", "content": "Yes?"},
    ]
    assert body["fallbacks"] == "default"
    assert "metadata" not in body  # nothing that identifies a student
    assert text == "Hello"
    # 1,000 x $2 and 200 x $10 for each million tokens is $0.004.
    assert reply == Reply("finished", 4_000_000, 1000, 200)


def test_pictures_come_before_the_question_and_are_paid_for() -> None:
    sent: list[bytes] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        sent.append(request.content)
        return stream()

    pictures = tuple(Picture("Page", page, b"\xff\xd8\xff") for page in (5, 6))
    turn = Turn("user", "Explain this", pictures)
    list(claude(handler).write("Rules", [turn]))
    content = json.loads(sent[0])["messages"][0]["content"]
    assert [part.get("text") for part in content] == [
        "Page 5:", None, "Page 6:", None, "Explain this",
    ]  # fmt: skip
    assert content[1]["source"] == {"type": "base64", "media_type": "image/jpeg", "data": "/9j/"}
    model = claude(handler)
    extra = model.most_it_can_cost("", [turn]) - model.most_it_can_cost(
        "", [Turn("user", "Explain this")]
    )
    # Two pictures of at most 4,784 tokens each, stored, in two tries.
    assert extra >= 2 * 2 * 4_784 * 2_500


def test_the_cost_counts_remembered_text_and_every_attempt() -> None:
    first = {"cache_creation_input_tokens": 1000, "cache_read_input_tokens": 10_000, **USAGE}
    second = {"cache_creation_input_tokens": 0, "cache_read_input_tokens": 0, **USAGE}
    attempts = [
        {"type": "message", "model": MODEL, "cache_creation": None, **first},
        {"type": "fallback_message", "model": "claude-sonnet-5", "cache_creation": None, **second},
    ]
    _, reply = ask(lambda _: stream(usage=USAGE | {"iterations": attempts}))
    assert reply == Reply("finished", 2 * 4_000_000 + 2_500_000 + 1_000_000, 13_000, 400)


@pytest.mark.parametrize(
    ("reason", "ending"),
    [("max_tokens", "too_long"), ("refusal", "declined"), ("something_new", "broken")],
)
def test_every_other_ending_is_told_apart(reason: str, ending: str) -> None:
    _, reply = ask(lambda _: stream(reason))
    assert (reply.ending, reply.output_tokens) == (ending, 200)


def test_a_wrong_key_costs_nothing_and_is_not_repeated_in_the_error() -> None:
    error = {"type": "error", "error": {"type": "authentication_error", "message": "test-key"}}
    with pytest.raises(ModelFailed) as caught:
        ask(lambda _: httpx2.Response(401, json=error))
    assert str(caught.value) == "status 401"
    assert not caught.value.may_have_cost


def test_a_stream_that_breaks_off_may_have_cost() -> None:
    with pytest.raises(ModelFailed) as caught:
        ask(lambda _: stream(None))
    assert caught.value.may_have_cost


def test_a_lost_connection_is_tried_twice_and_may_have_cost() -> None:
    tries = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        tries.append(1)
        raise httpx2.ReadTimeout("slow", request=request)

    with pytest.raises(ModelFailed) as caught:
        ask(handler)
    assert caught.value.may_have_cost
    assert len(tries) == TRIES


def test_the_most_it_can_cost_covers_any_language() -> None:
    model = claude(lambda _: stream())
    hindi = model.most_it_can_cost("", [Turn("user", "नमस्ते" * 100)])
    assert hindi > model.most_it_can_cost("", [Turn("user", "hello!" * 100)])
    # Even the longest chat must fit the monthly limit of $5 many times.
    assert model.most_it_can_cost("x" * 20_000, [Turn("user", "x" * 40_000)]) < 500_000_000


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
            "proxy_secret": "s" * 32,
            "postgres_sslmode": "require",
            "ai_api_key": key,
        }
    )
    monkeypatch.setattr(gateway, "get_settings", lambda: settings)
    ai = gateway.get_ai.__wrapped__()
    assert (ai.practice, ai.available) == (practice, available)
    assert ai.monthly_limit == 5_000_000_000
