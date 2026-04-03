from __future__ import annotations

from langchain_core.messages import AIMessage

from core.query_engine import QueryEngine
from models.messages import Message
from permissions.adapter import BypassApprovalAdapter
from testing_support import ScriptedChatModel, ScriptedProvider, UpperTool
from tools.registry import ToolRegistry


def test_query_engine_runs_tool_loop_and_reinjects_tool_result() -> None:
    model = ScriptedChatModel(
        responses=[
            AIMessage(
                content="",
                tool_calls=[{"name": "upper", "args": {"text": "hello"}, "id": "call_1"}],
            ),
            AIMessage(content="done"),
        ],
        seen_messages=[],
    )
    engine = QueryEngine(
        ScriptedProvider(model),
        tool_registry=ToolRegistry([UpperTool()]),
        approval_adapter=BypassApprovalAdapter(),
    )

    events = list(
        engine.run(
            [Message(role="user", content="please use a tool")],
            thread_id="thread-1",
        )
    )

    assert [event.type for event in events] == [
        "request_start",
        "message",
        "tool_call",
        "tool_result",
        "message",
        "request_end",
    ]
    assert events[1].message is not None
    assert events[1].message.metadata["tool_calls"][0]["id"] == "call_1"
    assert events[3].tool_result is not None
    assert events[3].tool_result.content == "HELLO"
    assert len(model.seen_messages) == 2
    assert events[-1].stop_reason == "completed"


def test_query_engine_handles_tool_calls_without_id() -> None:
    model = ScriptedChatModel(
        responses=[
            AIMessage(
                content="",
                tool_calls=[{"name": "upper", "args": {"text": "hello"}, "id": None}],
            ),
            AIMessage(content="done"),
        ],
        seen_messages=[],
    )
    engine = QueryEngine(
        ScriptedProvider(model),
        tool_registry=ToolRegistry([UpperTool()]),
        approval_adapter=BypassApprovalAdapter(),
    )

    events = list(
        engine.run(
            [Message(role="user", content="use tool")],
            thread_id="thread-missing-id",
        )
    )

    tool_call_event = next(event for event in events if event.type == "tool_call")
    assert tool_call_event.tool_call is not None
    assert tool_call_event.tool_call.id.startswith("call_")
    assert events[-1].type == "request_end"


def test_query_engine_reuses_thread_state_for_follow_up_messages() -> None:
    model = ScriptedChatModel(
        responses=[
            AIMessage(content="first"),
            AIMessage(content="second"),
        ],
        seen_messages=[],
    )
    engine = QueryEngine(ScriptedProvider(model))

    list(engine.run([Message(role="user", content="hello")], thread_id="thread-1"))
    list(engine.run([Message(role="user", content="again")], thread_id="thread-1"))

    assert [message.content for message in model.seen_messages[0]] == ["hello"]
    assert [message.content for message in model.seen_messages[1]] == [
        "hello",
        "first",
        "again",
    ]


def test_query_engine_preserves_tool_calls_when_replaying_assistant_history() -> None:
    model = ScriptedChatModel(
        responses=[AIMessage(content="done")],
        seen_messages=[],
    )
    engine = QueryEngine(ScriptedProvider(model))

    events = list(
        engine.run(
            [
                Message(
                    role="assistant",
                    content="",
                    metadata={
                        "tool_calls": [
                            {"id": "call_1", "name": "upper", "args": {"text": "hello"}}
                        ]
                    },
                ),
                Message(
                    role="tool",
                    content="HELLO",
                    metadata={
                        "tool_call_id": "call_1",
                        "tool_name": "upper",
                        "is_error": False,
                    },
                ),
                Message(role="user", content="continue"),
            ],
            thread_id="thread-1",
        )
    )

    assistant_message = model.seen_messages[0][0]
    assert isinstance(assistant_message, AIMessage)
    assert assistant_message.tool_calls[0]["id"] == "call_1"
    assert events[-1].stop_reason == "completed"
