from __future__ import annotations

from collections.abc import Iterator
from uuid import uuid4

from langchain_core.messages import AIMessage, ToolMessage
from langgraph.errors import GraphRecursionError

from core.agent_runtime import AgentRuntime, from_ai_message, to_tool_result
from core.events import StreamEvent
from models.messages import Message
from models.tools import ToolCall


def _normalize_stream_tool_call(tool_call: object) -> ToolCall | None:
    if not isinstance(tool_call, dict):
        return None

    raw_id = tool_call.get("id")
    call_id = str(raw_id) if raw_id else f"call_{uuid4()}"
    name = str(tool_call.get("name", "tool"))
    raw_args = tool_call.get("args", tool_call.get("arguments", {}))
    arguments = raw_args if isinstance(raw_args, dict) else {}

    return ToolCall(id=call_id, name=name, arguments=arguments)


def run_query_loop(
    messages: list[Message],
    *,
    runtime: AgentRuntime,
    thread_id: str | None = None,
    max_turns: int = 8,
    retry_limit: int = 1,
) -> Iterator[StreamEvent]:
    attempts = 0
    effective_thread_id = thread_id or f"ephemeral-{uuid4()}"

    while True:
        yield StreamEvent(type="request_start", turn=1)
        try:
            for message, _metadata in runtime.stream(
                messages,
                thread_id=effective_thread_id,
                max_turns=max_turns,
            ):
                if isinstance(message, AIMessage):
                    assistant_message = from_ai_message(message)
                    yield StreamEvent(
                        type="message",
                        message=assistant_message,
                        turn=1,
                    )
                    for tool_call in message.tool_calls:
                        normalized_tool_call = _normalize_stream_tool_call(tool_call)
                        if normalized_tool_call is None:
                            continue
                        yield StreamEvent(
                            type="tool_call",
                            tool_call=normalized_tool_call,
                            turn=1,
                        )
                elif isinstance(message, ToolMessage):
                    tool_result = to_tool_result(message)
                    tool_message = Message(
                        role="tool",
                        content=tool_result.content,
                        metadata={
                            "tool_call_id": tool_result.tool_call_id,
                            "tool_name": tool_result.name,
                            "is_error": tool_result.is_error,
                            "turn": 1,
                            "artifact": message.artifact,
                        },
                    )
                    yield StreamEvent(
                        type="tool_result",
                        message=tool_message,
                        tool_result=tool_result,
                        turn=1,
                    )
            yield StreamEvent(type="request_end", turn=1, stop_reason="completed")
            return
        except GraphRecursionError:
            yield StreamEvent(type="request_end", turn=1, stop_reason="max_turns")
            return
        except Exception as exc:
            if runtime.provider.is_retryable_error(exc) and attempts < retry_limit:
                attempts += 1
                yield StreamEvent(type="request_retry", turn=1, error=str(exc))
                continue
            yield StreamEvent(type="error", turn=1, error=str(exc))
            yield StreamEvent(type="request_end", turn=1, stop_reason="provider_error")
            return
