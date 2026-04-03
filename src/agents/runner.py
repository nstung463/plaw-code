"""Agent runner for executing sub-agents."""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Any

from agents.models import (
    AgentDefinition,
    AgentExecutorConfig,
    AgentId,
    AgentTask,
    AgentTaskResult,
    AgentType,
    SubagentContext,
)
from core.agent_runtime import AgentRuntime, AgentRuntimeConfig
from models.messages import Message
from providers.base import Provider
from tools.base import BaseTool
from tools.registry import ToolRegistry


@dataclass
class AgentSpawnResult:
    """Result from spawning an agent."""

    agent_id: AgentId
    success: bool
    error: str | None = None


class AgentRunner:
    """Runner for executing sub-agents within the parent runtime."""

    def __init__(
        self,
        provider: Provider,
        tool_registry: ToolRegistry,
        *,
        max_turns: int = 8,
    ) -> None:
        self._provider = provider
        self._tool_registry = tool_registry
        self._max_turns = max_turns
        self._active_tasks: dict[str, AgentTask] = {}
        self._shared_state: dict[str, Any] = {}

    def spawn_agent(
        self,
        definition: AgentDefinition,
        prompt_messages: list[dict[str, Any]],
        context: SubagentContext | None = None,
    ) -> AgentSpawnResult:
        """Spawn a new sub-agent asynchronously."""
        import threading

        if context is None:
            context = SubagentContext(agent_id="")

        if definition.agent_type == AgentType.LOCAL_AGENT:
            agent_id = AgentId.local()
        elif definition.agent_type == AgentType.REMOTE_AGENT:
            agent_id = AgentId.remote()
        elif definition.agent_type == AgentType.IN_PROCESS_TEAMMATE:
            agent_id = AgentId.teammate()
        else:
            agent_id = AgentId.local()

        context.agent_id = str(agent_id)

        task = AgentTask(
            task_id=str(uuid.uuid4()),
            agent_definition=definition,
            prompt_messages=prompt_messages,
            context=context,
            status="running",
        )
        self._active_tasks[str(agent_id)] = task

        thread = threading.Thread(
            target=self._run_agent_task,
            args=(task,),
            daemon=True,
        )
        thread.start()

        return AgentSpawnResult(agent_id=agent_id, success=True)

    def _run_agent_task(self, task: AgentTask) -> None:
        """Run agent task in background thread."""
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                messages = loop.run_until_complete(self._execute_agent(task))
                task.result = AgentTaskResult(
                    agent_id=task.context.agent_id if task.context else "",
                    success=True,
                    messages=[
                        msg.model_dump() if hasattr(msg, "model_dump") else msg
                        for msg in messages
                    ],
                )
            finally:
                loop.close()
        except Exception as exc:
            task.result = AgentTaskResult(
                agent_id=task.context.agent_id if task.context else "",
                success=False,
                error=str(exc),
            )
        finally:
            task.status = "completed"

    async def _execute_agent(self, task: AgentTask) -> list[Message]:
        """Execute agent and return messages."""
        config = AgentExecutorConfig(max_turns=self._max_turns)

        filtered_registry = self._tool_registry
        if task.agent_definition.tool_names:
            from tools.registry import ToolRegistry
            from tools.base import BaseTool

            allowed_names = set(task.agent_definition.tool_names)
            tools: list[BaseTool] = []
            for name in allowed_names:
                tool = self._tool_registry.get(name)
                if tool:
                    tools.append(tool)
            filtered_registry = ToolRegistry(tools)

        agent_runtime = AgentRuntime(
            provider=self._provider,
            tool_registry=filtered_registry,
            config=AgentRuntimeConfig(
                max_turns=config.max_turns,
                system_prompt=task.agent_definition.prompt or config.system_prompt,
            ),
        )

        messages = [
            Message(
                role=msg["role"],
                content=msg["content"],
                metadata=msg.get("metadata", {}),
            )
            for msg in task.prompt_messages
        ]

        collected: list[Message] = []
        async for event in agent_runtime.astream(messages):
            if hasattr(event, "message"):
                collected.append(event.message)

        return collected

    async def astream(
        self,
        messages: list[Message],
        *,
        thread_id: str | None = None,
    ) -> Iterator[Message]:
        """Stream messages from an agent."""
        runtime = AgentRuntime(
            provider=self._provider,
            tool_registry=self._tool_registry,
            config=AgentRuntimeConfig(max_turns=self._max_turns),
        )
        async for event in runtime.astream(messages, thread_id=thread_id):
            if hasattr(event, "message"):
                yield event.message

    def get_task(self, agent_id: str) -> AgentTask | None:
        """Get task status for an agent."""
        return self._active_tasks.get(agent_id)

    def get_result(self, agent_id: str) -> AgentTaskResult | None:
        """Get result for a completed agent."""
        task = self._active_tasks.get(agent_id)
        return task.result if task else None

    def list_active_agents(self) -> list[str]:
        """List IDs of active agents."""
        return [
            agent_id
            for agent_id, task in self._active_tasks.items()
            if task.status == "running"
        ]

    def shutdown_agent(self, agent_id: str) -> bool:
        """Shutdown a running agent."""
        task = self._active_tasks.get(agent_id)
        if task and task.status == "running":
            task.status = "cancelled"
            return True
        return False


class LocalAgentTool(BaseTool):
    """Tool for spawning local sub-agents."""

    name = "agent"
    description = "Spawn a sub-agent to execute tasks independently"
    concurrency_safe = False
    mutates_state = True

    _runner: AgentRunner

    def __init__(self, runner: AgentRunner) -> None:
        super().__init__()
        self._runner = runner

    def execute(self, tool_input: BaseModel) -> ToolResult:
        """Execute the agent tool."""
        return ToolResult(
            tool_call_id="",
            name=self.name,
            content="Agent spawning is asynchronous. Use /agent command instead.",
            is_error=False,
        )
