from __future__ import annotations

from collections.abc import Iterator

from pathlib import Path

from core.agent_runtime import AgentRuntime, AgentRuntimeConfig
from core.events import StreamEvent
from core.query_loop import run_query_loop
from models.messages import Message
from permissions.adapter import ApprovalAdapter, NoOpApprovalAdapter
from permissions.models import ToolPermissionContext
from providers.base import Provider
from tools import create_default_tool_registry
from tools.registry import ToolRegistry


class QueryEngine:
    """Phase 2 skeleton for the multi-turn model/tool loop."""

    def __init__(
        self,
        provider: Provider,
        *,
        tool_registry: ToolRegistry | None = None,
        workspace_root: Path | None = None,
        max_turns: int = 8,
        system_prompt: str | None = None,
        retry_limit: int = 1,
        permission_context: ToolPermissionContext | None = None,
        approval_adapter: ApprovalAdapter | None = None,
    ) -> None:
        self.provider = provider
        self.workspace_root = (workspace_root or Path.cwd()).resolve()
        self.tool_registry = tool_registry or create_default_tool_registry(self.workspace_root)
        self.max_turns = max_turns
        self.retry_limit = retry_limit
        self.permission_context = permission_context or ToolPermissionContext()
        self.approval_adapter = approval_adapter or NoOpApprovalAdapter()
        self.runtime = AgentRuntime(
            provider,
            self.tool_registry,
            config=AgentRuntimeConfig(max_turns=max_turns, system_prompt=system_prompt),
            permission_context=self.permission_context,
            approval_adapter=self.approval_adapter,
        )

    def has_thread(self, thread_id: str) -> bool:
        return self.runtime.has_thread(thread_id)

    def run(
        self,
        messages: list[Message],
        *,
        thread_id: str | None = None,
    ) -> Iterator[StreamEvent]:
        yield from run_query_loop(
            messages,
            runtime=self.runtime,
            thread_id=thread_id,
            max_turns=self.max_turns,
            retry_limit=self.retry_limit,
        )
