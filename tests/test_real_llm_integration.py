from __future__ import annotations

import os

import pytest

from core.query_engine import QueryEngine
from models.messages import Message
from providers.provider import AnthropicProvider
from tools.registry import ToolRegistry


@pytest.mark.integration
def test_query_engine_can_run_with_real_anthropic_llm() -> None:
    if not os.getenv("ANTHROPIC_API_KEY"):
        pytest.skip("ANTHROPIC_API_KEY is not set")

    model_name = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4")
    engine = QueryEngine(
        AnthropicProvider(model_name=model_name),
        tool_registry=ToolRegistry([]),
        max_turns=1,
    )

    events = list(
        engine.run([Message(role="user", content="Reply with a short greeting.")])
    )

    assistant_messages = [
        event.message
        for event in events
        if event.type == "message" and event.message is not None
    ]

    error_events = [
        event for event in events if event.type == "error" and event.error is not None
    ]
    if error_events and not assistant_messages:
        pytest.skip(f"Provider error during integration run: {error_events[0].error}")

    assert assistant_messages
    assert assistant_messages[0].content.strip()
