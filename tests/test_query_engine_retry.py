from __future__ import annotations

from langchain_core.messages import AIMessage

from core.query_engine import QueryEngine
from core.app import PlawCodeApp
from models.messages import Message
from permissions.adapter import BypassApprovalAdapter
from providers.base import ProviderError
from testing_support import UpperTool
from testing_support import ScriptedChatModel, ScriptedProvider
from tools.registry import ToolRegistry


def test_query_engine_retries_retryable_provider_errors() -> None:
    model = ScriptedChatModel(
        responses=[AIMessage(content="recovered")],
        failures={0: ProviderError("temporary failure", retryable=True)},
        seen_messages=[],
    )
    engine = QueryEngine(ScriptedProvider(model), retry_limit=1)

    events = list(engine.run([Message(role="user", content="hello")], thread_id="thread-1"))

    assert [event.type for event in events] == [
        "request_start",
        "request_retry",
        "request_start",
        "message",
        "request_end",
    ]
    assert events[1].error == "temporary failure"
    assert events[-1].stop_reason == "completed"


def test_query_engine_stops_after_max_turns() -> None:
    model = ScriptedChatModel(
        responses=[
            AIMessage(content="", tool_calls=[{"name": "upper", "args": {"text": "a"}, "id": "call_1"}]),
            AIMessage(content="", tool_calls=[{"name": "upper", "args": {"text": "b"}, "id": "call_2"}]),
            AIMessage(content="", tool_calls=[{"name": "upper", "args": {"text": "c"}, "id": "call_3"}]),
        ],
        seen_messages=[],
    )
    engine = QueryEngine(
        ScriptedProvider(model),
        tool_registry=ToolRegistry([UpperTool()]),
        max_turns=2,
        approval_adapter=BypassApprovalAdapter(),
    )

    events = list(engine.run([Message(role="user", content="loop")], thread_id="thread-1"))

    assert [event.type for event in events] == [
        "request_start",
        "message",
        "tool_call",
        "tool_result",
        "message",
        "tool_call",
        "tool_result",
        "request_end",
    ]
    assert events[-1].stop_reason == "max_turns"


def test_app_resume_replays_tool_turns_and_error_state(tmp_path) -> None:
    first_model = ScriptedChatModel(
        responses=[
            AIMessage(content="", tool_calls=[{"name": "upper", "args": {"text": "a"}, "id": "call_1"}]),
            AIMessage(content="done"),
        ],
        seen_messages=[],
    )
    app = PlawCodeApp(
        tmp_path,
        provider=ScriptedProvider(first_model),
        approval_adapter=BypassApprovalAdapter(),
    )
    session_id, _messages = app.run_prompt("go")

    failing_tool_message = Message(
        role="tool",
        content="denied",
        metadata={
            "tool_call_id": "call_err",
            "tool_name": "upper",
            "is_error": True,
            "artifact": {"is_error": True, "tool_name": "upper"},
        },
    )
    app.history.append(session_id, failing_tool_message)

    replay_model = ScriptedChatModel(
        responses=[AIMessage(content="continued")],
        seen_messages=[],
    )
    resumed_app = PlawCodeApp(
        tmp_path,
        provider=ScriptedProvider(replay_model),
        approval_adapter=BypassApprovalAdapter(),
    )
    resumed_app.run_prompt("again", session_id=session_id)

    replayed_messages = replay_model.seen_messages[0]
    assistant_message = next(
        message
        for message in replayed_messages
        if isinstance(message, AIMessage) and message.tool_calls
    )
    tool_message = next(
        message
        for message in replayed_messages
        if getattr(message, "tool_call_id", None) == "call_err"
    )
    assert isinstance(assistant_message, AIMessage)
    assert assistant_message.tool_calls[0]["id"] == "call_1"
    assert tool_message.status == "error"
