"""Tests for subagent runner."""

import pytest

from agents.models import (
    AgentDefinition,
    AgentExecutorConfig,
    AgentId,
    AgentTask,
    AgentTaskResult,
    AgentType,
    SubagentContext,
)
from agents.runner import AgentRunner, AgentSpawnResult


class TestAgentId:
    def test_local_agent_id(self) -> None:
        agent_id = AgentId.local()
        assert agent_id.type == AgentType.LOCAL_AGENT
        assert agent_id.id.startswith("a")

    def test_local_agent_id_with_custom_id(self) -> None:
        agent_id = AgentId.local("a-custom123")
        assert agent_id.id == "a-custom123"
        assert agent_id.type == AgentType.LOCAL_AGENT

    def test_remote_agent_id(self) -> None:
        agent_id = AgentId.remote()
        assert agent_id.type == AgentType.REMOTE_AGENT
        assert agent_id.id.startswith("r")

    def test_teammate_agent_id(self) -> None:
        agent_id = AgentId.teammate()
        assert agent_id.type == AgentType.IN_PROCESS_TEAMMATE
        assert agent_id.id.startswith("t")

    def test_agent_id_equality(self) -> None:
        id1 = AgentId.local("a-test123")
        id2 = AgentId.local("a-test123")
        id3 = AgentId.local("a-other")
        assert id1 == id2
        assert id1 != id3

    def test_agent_id_repr(self) -> None:
        agent_id = AgentId.local("a-test123")
        assert "a-test123" in repr(agent_id)
        assert "local_agent" in repr(agent_id)


class TestAgentDefinition:
    def test_default_agent_definition(self) -> None:
        definition = AgentDefinition(name="test-agent")
        assert definition.name == "test-agent"
        assert definition.agent_type == AgentType.LOCAL_AGENT
        assert definition.prompt is None
        assert definition.mcp_servers == []
        assert definition.tool_names == []

    def test_agent_definition_with_options(self) -> None:
        definition = AgentDefinition(
            name="special-agent",
            agent_type=AgentType.REMOTE_AGENT,
            prompt="You are a helpful assistant",
            mcp_servers=["github"],
            tool_names=["read", "write"],
        )
        assert definition.name == "special-agent"
        assert definition.agent_type == AgentType.REMOTE_AGENT
        assert definition.prompt == "You are a helpful assistant"
        assert definition.mcp_servers == ["github"]
        assert definition.tool_names == ["read", "write"]


class TestAgentTaskResult:
    def test_successful_result(self) -> None:
        result = AgentTaskResult(
            agent_id="a-123",
            success=True,
            messages=[{"role": "user", "content": "Hello"}],
        )
        assert result.success is True
        assert result.error is None
        assert len(result.messages) == 1

    def test_failed_result(self) -> None:
        result = AgentTaskResult(
            agent_id="a-123",
            success=False,
            error="Something went wrong",
        )
        assert result.success is False
        assert result.error == "Something went wrong"


class TestSubagentContext:
    def test_default_context(self) -> None:
        context = SubagentContext(agent_id="a-123")
        assert context.agent_id == "a-123"
        assert context.parent_agent_id is None
        assert context.shared_app_state == {}
        assert context.abort_on_shutdown is True

    def test_context_with_parent(self) -> None:
        context = SubagentContext(
            agent_id="a-child",
            parent_agent_id="a-parent",
            shared_app_state={"key": "value"},
        )
        assert context.agent_id == "a-child"
        assert context.parent_agent_id == "a-parent"
        assert context.shared_app_state == {"key": "value"}


class TestAgentTask:
    def test_task_initial_state(self) -> None:
        definition = AgentDefinition(name="test")
        task = AgentTask(
            task_id="t-123",
            agent_definition=definition,
            prompt_messages=[],
        )
        assert task.task_id == "t-123"
        assert task.status == "pending"
        assert task.result is None

    def test_task_with_context(self) -> None:
        definition = AgentDefinition(name="test")
        context = SubagentContext(agent_id="a-123")
        task = AgentTask(
            task_id="t-123",
            agent_definition=definition,
            prompt_messages=[],
            context=context,
        )
        assert task.context is not None
        assert task.context.agent_id == "a-123"


class TestAgentExecutorConfig:
    def test_default_config(self) -> None:
        config = AgentExecutorConfig()
        assert config.max_turns == 8
        assert config.max_tokens is None
        assert config.timeout is None
        assert config.system_prompt is None

    def test_config_with_values(self) -> None:
        config = AgentExecutorConfig(
            max_turns=16,
            max_tokens=10000,
            timeout=300.0,
            system_prompt="Custom system prompt",
        )
        assert config.max_turns == 16
        assert config.max_tokens == 10000
        assert config.timeout == 300.0
        assert config.system_prompt == "Custom system prompt"


class TestAgentSpawnResult:
    def test_successful_spawn(self) -> None:
        agent_id = AgentId.local("a-spawned")
        result = AgentSpawnResult(agent_id=agent_id, success=True)
        assert result.success is True
        assert result.error is None

    def test_failed_spawn(self) -> None:
        agent_id = AgentId.local("a-spawned")
        result = AgentSpawnResult(
            agent_id=agent_id,
            success=False,
            error="Connection failed",
        )
        assert result.success is False
        assert result.error == "Connection failed"
