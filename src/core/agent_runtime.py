from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any
from uuid import uuid4

from langchain.agents import create_agent
from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_core.tools import StructuredTool
from langgraph.checkpoint.memory import InMemorySaver

from core.compaction import CompactionMiddleware, ReactiveCompactStrategy
from core.token_budget import TokenBudgetTracker
from core.tool_orchestrator import execute_tool_call
from models.messages import Message, Usage
from models.tools import ToolCall, ToolResult
from permissions.adapter import ApprovalAdapter, NoOpApprovalAdapter
from permissions.models import ToolPermissionContext
from providers.base import Provider
from tools.registry import ToolRegistry


@dataclass(slots=True)
class AgentRuntimeConfig:
    system_prompt: str | None = None
    max_turns: int = 8
    context_window: int = 200_000  # Default context window size
    model_name: str = "claude-sonnet-4"  # For token counting
    enable_compaction: bool = True  # Auto-compaction enabled by default
    compaction_threshold: float = 0.75  # Trigger at 75% usage


class AgentRuntime:
    def __init__(
        self,
        provider: Provider,
        tool_registry: ToolRegistry,
        *,
        checkpointer: InMemorySaver | None = None,
        config: AgentRuntimeConfig | None = None,
        permission_context: ToolPermissionContext | None = None,
        approval_adapter: ApprovalAdapter | None = None,
    ) -> None:
        self.provider = provider
        self.tool_registry = tool_registry
        self.checkpointer = checkpointer or InMemorySaver()
        self.config = config or AgentRuntimeConfig()
        self.permission_context = permission_context or ToolPermissionContext()
        self.approval_adapter = approval_adapter or NoOpApprovalAdapter()

        # Initialize Phase 1 components
        self.token_budget_tracker = TokenBudgetTracker(
            context_window=self.config.context_window,
            model=self.config.model_name,
        )

        if self.config.enable_compaction:
            compaction_strategy = ReactiveCompactStrategy(provider=self.provider)
            self.compaction_middleware = CompactionMiddleware(
                strategy=compaction_strategy,
                threshold=self.config.compaction_threshold,
                preserve_recent=10,
            )
        else:
            self.compaction_middleware = None

        self.agent = create_agent(
            model=self.provider.get_chat_model(),
            tools=self._build_tools(),
            checkpointer=self.checkpointer,
            system_prompt=self.config.system_prompt,
            name="claude_code_runtime",
        )

    def has_thread(self, thread_id: str) -> bool:
        config = {"configurable": {"thread_id": thread_id}}
        return self.checkpointer.get_tuple(config) is not None

    async def _apply_compaction(
        self, messages: list[Message]
    ) -> tuple[list[Message], str | None]:
        """Apply auto-compaction if needed.

        Args:
            messages: Input messages

        Returns:
            Tuple of (compacted messages, compaction notice or None)
        """
        if not self.compaction_middleware:
            return messages, None

        compacted, result = await self.compaction_middleware.compact_messages(
            messages=messages,
            context_window=self.config.context_window,
            model=self.config.model_name,
        )

        if result:
            notice = (
                f"⚡ Auto-compacted: {result.original_count} → "
                f"{result.compacted_count} messages "
                f"({result.reduction_ratio * 100:.0f}% token reduction)"
            )
            return compacted, notice

        return messages, None

    def stream(
        self,
        messages: list[Message],
        *,
        thread_id: str | None,
        max_turns: int,
    ) -> Any:
        config: dict[str, Any] = {"recursion_limit": max(2, max_turns * 2)}
        if thread_id is not None:
            config["configurable"] = {"thread_id": thread_id}
        payload = {"messages": [to_langchain_message(message) for message in messages]}
        yield from self.agent.stream(payload, config=config, stream_mode="messages")

    async def astream(
        self,
        messages: list[Message],
        *,
        thread_id: str | None = None,
    ) -> Iterator[Message]:
        """Async stream messages from the agent."""
        config: dict[str, Any] = {"recursion_limit": max(2, self.config.max_turns * 2)}
        if thread_id is not None:
            config["configurable"] = {"thread_id": thread_id}
        payload = {"messages": [to_langchain_message(message) for message in messages]}

        async for chunk in self.agent.astream(
            payload, config=config, stream_mode="messages"
        ):
            if isinstance(chunk, tuple) and len(chunk) >= 2:
                _, chunk_data = chunk
                if hasattr(chunk_data, "content"):
                    content = chunk_data.content
                    if isinstance(content, list):
                        for item in content:
                            if hasattr(item, "type") and item.type == "tool":
                                msg = from_ai_message(item, turn=1)
                                yield msg
                    elif isinstance(content, AIMessage):
                        msg = from_ai_message(content, turn=1)
                        yield msg

    def _build_tools(self) -> list[StructuredTool]:
        tools: list[StructuredTool] = []
        for name in self.tool_registry.list_names():
            tool = self.tool_registry.get(name)
            if tool is None:
                continue

            def _execute_tool(_tool=tool, **kwargs: Any) -> tuple[str, dict[str, Any]]:
                tool_call = ToolCall(id="runtime", name=_tool.name, arguments=kwargs)
                result = execute_tool_call(
                    tool_call,
                    self.tool_registry,
                    self.permission_context,
                    self.approval_adapter,
                )
                return (
                    result.content,
                    {
                        "is_error": result.is_error,
                        "tool_name": result.name,
                        "metadata": result.metadata,
                    },
                )

            tools.append(
                StructuredTool.from_function(
                    func=_execute_tool,
                    name=tool.name,
                    description=tool.description,
                    args_schema=tool.input_model,
                    infer_schema=False,
                    response_format="content_and_artifact",
                )
            )
        return tools


def extract_text_content(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and item.get("type") == "text":
                parts.append(str(item.get("text", "")))
        return "".join(parts)
    return str(content)


def to_langchain_message(message: Message) -> BaseMessage:
    if message.role == "user":
        return HumanMessage(content=message.content)
    if message.role == "assistant":
        return AIMessage(
            content=message.content,
            tool_calls=_get_tool_calls(message.metadata),
        )
    if message.role == "system":
        return SystemMessage(content=message.content)
    if message.role == "tool":
        return ToolMessage(
            content=message.content,
            tool_call_id=str(message.metadata.get("tool_call_id", message.id)),
            name=str(message.metadata.get("tool_name", "tool")),
            artifact=message.metadata.get("artifact"),
            status="error" if bool(message.metadata.get("is_error")) else "success",
        )
    return SystemMessage(content=message.content)


def from_ai_message(message: AIMessage, *, turn: int | None = None) -> Message:
    usage_metadata = getattr(message, "usage_metadata", None)
    usage = None
    if usage_metadata is not None:
        usage = Usage(
            input_tokens=int(
                getattr(usage_metadata, "input_tokens", 0)
                or usage_metadata.get("input_tokens", 0)
            ),
            output_tokens=int(
                getattr(usage_metadata, "output_tokens", 0)
                or usage_metadata.get("output_tokens", 0)
            ),
        )

    return Message(
        role="assistant",
        content=extract_text_content(message.content),
        metadata={
            "turn": turn or 1,
            "tool_calls": normalize_tool_calls(message.tool_calls),
        },
        usage=usage,
    )


def to_tool_result(message: ToolMessage) -> ToolResult:
    artifact = message.artifact if isinstance(message.artifact, dict) else {}
    status = getattr(message, "status", "success")
    raw_tool_call_id = getattr(message, "tool_call_id", None)
    tool_call_id = str(raw_tool_call_id) if raw_tool_call_id else f"call_{uuid4()}"
    return ToolResult(
        tool_call_id=tool_call_id,
        name=message.name or "tool",
        content=extract_text_content(message.content),
        is_error=bool(artifact.get("is_error")) or status == "error",
    )


def normalize_tool_calls(tool_calls: list[dict[str, Any]]) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    for tool_call in tool_calls:
        raw_id = tool_call.get("id")
        tool_call_id = str(raw_id) if raw_id else f"call_{uuid4()}"
        raw_args = tool_call.get("args", tool_call.get("arguments", {}))
        args = raw_args if isinstance(raw_args, dict) else {}
        normalized.append(
            {
                "id": tool_call_id,
                "name": str(tool_call.get("name", "tool")),
                "args": args,
            }
        )
    return normalized


def _get_tool_calls(metadata: dict[str, Any]) -> list[dict[str, Any]]:
    tool_calls = metadata.get("tool_calls", [])
    if not isinstance(tool_calls, list):
        return []
    return normalize_tool_calls(
        [tool_call for tool_call in tool_calls if isinstance(tool_call, dict)]
    )
