"""Tests for plaw.agent — the core agentic loop."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from plaw.agent import Agent
from plaw.tools.base import Tool


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

class _EchoTool(Tool):
    """Returns whatever text is passed to it — useful for testing."""

    name = "echo"
    description = "Echo text back."
    parameters = {
        "type": "object",
        "properties": {"text": {"type": "string"}},
        "required": ["text"],
    }

    def run(self, text: str) -> str:
        return f"ECHO: {text}"


def _make_text_response(content: str) -> Any:
    """Build a fake OpenAI ChatCompletionMessage with no tool calls."""
    msg = SimpleNamespace(content=content, tool_calls=None)
    return msg


def _make_tool_call_response(name: str, args_json: str, call_id: str = "call_1") -> Any:
    """Build a fake assistant message with one tool call."""
    func = SimpleNamespace(name=name, arguments=args_json)
    tool_call = SimpleNamespace(id=call_id, function=func)
    msg = SimpleNamespace(content=None, tool_calls=[tool_call])
    return msg


def _make_client(*messages: Any) -> MagicMock:
    """Return a mock OpenAI client whose completions cycle through *messages*."""
    client = MagicMock()
    responses = [SimpleNamespace(choices=[SimpleNamespace(message=m)]) for m in messages]
    client.chat.completions.create.side_effect = responses
    return client


# ---------------------------------------------------------------------------
# Basic chat
# ---------------------------------------------------------------------------

def test_chat_returns_plain_text():
    client = _make_client(_make_text_response("Hello, world!"))
    agent = Agent(client=client, model="test-model")
    reply = agent.chat("Hi")
    assert reply == "Hello, world!"


def test_chat_adds_messages_to_memory():
    client = _make_client(_make_text_response("Reply"))
    agent = Agent(client=client, model="test-model")
    agent.chat("Question")
    roles = [m["role"] for m in agent.memory.dict_messages]
    assert "user" in roles
    assert "assistant" in roles


def test_chat_preserves_system_prompt():
    client = _make_client(_make_text_response("Hi"))
    agent = Agent(client=client, model="test-model", system_prompt="Be concise.")
    agent.chat("Hello")
    assert agent.memory.messages[0]["role"] == "system"
    assert "Be concise" in agent.memory.messages[0]["content"]


# ---------------------------------------------------------------------------
# Tool registration
# ---------------------------------------------------------------------------

def test_register_tool():
    agent = Agent(client=None, tools=[])
    agent.register_tool(_EchoTool())
    assert "echo" in agent.tools


def test_register_tool_without_name_raises():
    class _Bad(Tool):
        name = ""
        description = "x"
        def run(self, **kwargs): return ""

    agent = Agent(client=None, tools=[])
    with pytest.raises(ValueError):
        agent.register_tool(_Bad())


def test_tools_in_constructor():
    agent = Agent(client=None, tools=[_EchoTool()])
    assert "echo" in agent.tools


# ---------------------------------------------------------------------------
# Tool-call round trip
# ---------------------------------------------------------------------------

def test_agent_executes_tool_and_returns_final_reply():
    import json

    tool_response = _make_tool_call_response("echo", json.dumps({"text": "ping"}))
    final_response = _make_text_response("Done!")

    client = _make_client(tool_response, final_response)
    agent = Agent(client=client, model="test-model", tools=[_EchoTool()])
    reply = agent.chat("Call echo with ping")

    assert reply == "Done!"
    # Verify tool result was added to memory
    tool_messages = [m for m in agent.memory.dict_messages if m.get("role") == "tool"]
    assert len(tool_messages) == 1
    assert "ECHO: ping" in tool_messages[0]["content"]


def test_agent_handles_unknown_tool():
    import json

    tool_response = _make_tool_call_response("nonexistent_tool", json.dumps({"x": 1}))
    final_response = _make_text_response("I tried.")

    client = _make_client(tool_response, final_response)
    agent = Agent(client=client, model="test-model", tools=[])
    reply = agent.chat("Do something")

    tool_messages = [m for m in agent.memory.dict_messages if m.get("role") == "tool"]
    assert "unknown tool" in tool_messages[0]["content"].lower()
    assert reply == "I tried."


def test_agent_handles_bad_json_arguments():
    tool_response = _make_tool_call_response("echo", "NOT_VALID_JSON")
    final_response = _make_text_response("Recovered.")

    client = _make_client(tool_response, final_response)
    agent = Agent(client=client, model="test-model", tools=[_EchoTool()])
    reply = agent.chat("Go")

    tool_messages = [m for m in agent.memory.dict_messages if m.get("role") == "tool"]
    assert "parse" in tool_messages[0]["content"].lower()


# ---------------------------------------------------------------------------
# Max tool rounds safety valve
# ---------------------------------------------------------------------------

def test_agent_stops_after_max_tool_rounds():
    import json

    # Always return a tool call — never a plain text response
    tool_response = _make_tool_call_response("echo", json.dumps({"text": "loop"}))

    # We need max_tool_rounds + 2 responses (one extra for the final model call)
    max_rounds = 3
    responses = [tool_response] * (max_rounds + 1)

    client = _make_client(*responses)
    agent = Agent(client=client, model="test-model", tools=[_EchoTool()], max_tool_rounds=max_rounds)
    reply = agent.chat("Loop forever")

    assert "maximum" in reply.lower()


# ---------------------------------------------------------------------------
# Callbacks
# ---------------------------------------------------------------------------

def test_on_tool_call_callback_is_invoked():
    import json

    calls = []

    tool_response = _make_tool_call_response("echo", json.dumps({"text": "test"}))
    final_response = _make_text_response("OK")

    client = _make_client(tool_response, final_response)
    agent = Agent(
        client=client,
        model="test-model",
        tools=[_EchoTool()],
        on_tool_call=lambda name, args: calls.append((name, args)),
    )
    agent.chat("Use echo")
    assert len(calls) == 1
    assert calls[0][0] == "echo"
    assert calls[0][1] == {"text": "test"}


def test_on_tool_result_callback_is_invoked():
    import json

    results = []

    tool_response = _make_tool_call_response("echo", json.dumps({"text": "hi"}))
    final_response = _make_text_response("Done")

    client = _make_client(tool_response, final_response)
    agent = Agent(
        client=client,
        model="test-model",
        tools=[_EchoTool()],
        on_tool_result=lambda name, result: results.append((name, result)),
    )
    agent.chat("Use echo")
    assert len(results) == 1
    assert results[0][0] == "echo"
    assert "ECHO: hi" in results[0][1]


# ---------------------------------------------------------------------------
# Reset
# ---------------------------------------------------------------------------

def test_reset_clears_conversation():
    client = _make_client(_make_text_response("A"), _make_text_response("B"))
    agent = Agent(client=client, model="test-model", system_prompt="Sys")
    agent.chat("First message")
    agent.reset()
    # After reset only the system message should remain
    assert len(agent.memory) == 1
    assert agent.memory.messages[0]["role"] == "system"
