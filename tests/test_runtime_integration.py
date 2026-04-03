"""Integration tests for Phase 1 runtime integration."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from core.agent_runtime import AgentRuntime, AgentRuntimeConfig
from models.messages import Message
from providers.base import Provider
from tools.registry import ToolRegistry


@pytest.fixture
def mock_provider():
    """Create mock provider."""
    provider = MagicMock(spec=Provider)
    chat_model = AsyncMock()
    chat_model.ainvoke = AsyncMock(
        return_value=MagicMock(content="Mocked summary of conversation.")
    )
    provider.get_chat_model.return_value = chat_model
    return provider


@pytest.fixture
def tool_registry():
    """Create empty tool registry."""
    return ToolRegistry()


class TestRuntimeIntegration:
    """Tests for runtime integration with Phase 1 components."""

    def test_runtime_initialization_with_compaction(
        self, mock_provider, tool_registry
    ):
        """Test that runtime initializes with compaction enabled."""
        config = AgentRuntimeConfig(
            enable_compaction=True,
            context_window=100_000,
            model_name="claude-sonnet-4",
        )

        runtime = AgentRuntime(
            provider=mock_provider,
            tool_registry=tool_registry,
            config=config,
        )

        assert runtime.compaction_middleware is not None
        assert runtime.token_budget_tracker is not None
        assert runtime.config.context_window == 100_000

    def test_runtime_initialization_without_compaction(
        self, mock_provider, tool_registry
    ):
        """Test that runtime can disable compaction."""
        config = AgentRuntimeConfig(enable_compaction=False)

        runtime = AgentRuntime(
            provider=mock_provider,
            tool_registry=tool_registry,
            config=config,
        )

        assert runtime.compaction_middleware is None
        assert runtime.token_budget_tracker is not None

    async def test_apply_compaction_no_compaction_needed(
        self, mock_provider, tool_registry
    ):
        """Test that compaction is skipped when not needed."""
        config = AgentRuntimeConfig(
            enable_compaction=True,
            context_window=100_000,
        )

        runtime = AgentRuntime(
            provider=mock_provider,
            tool_registry=tool_registry,
            config=config,
        )

        # Create small message list (below threshold)
        messages = [
            Message(role="system", content="You are an assistant."),
            Message(role="user", content="Hello"),
            Message(role="assistant", content="Hi there!"),
        ]

        compacted, notice = await runtime._apply_compaction(messages)

        assert len(compacted) == len(messages)
        assert notice is None

    async def test_apply_compaction_triggers_when_needed(
        self, mock_provider, tool_registry
    ):
        """Test that compaction triggers when threshold exceeded."""
        config = AgentRuntimeConfig(
            enable_compaction=True,
            context_window=10_000,  # Small context window
            compaction_threshold=0.01,  # Very low threshold for testing
        )

        runtime = AgentRuntime(
            provider=mock_provider,
            tool_registry=tool_registry,
            config=config,
        )

        # Create large message list
        messages = [Message(role="system", content="You are an assistant.")]
        for i in range(50):
            # Add long messages to exceed threshold
            messages.append(
                Message(
                    role="user" if i % 2 == 0 else "assistant",
                    content="x" * 1000,  # Long content
                )
            )

        compacted, notice = await runtime._apply_compaction(messages)

        # Should trigger compaction
        assert len(compacted) < len(messages)
        assert notice is not None
        assert "Auto-compacted" in notice

    async def test_token_budget_tracking(self, mock_provider, tool_registry):
        """Test token budget tracking."""
        config = AgentRuntimeConfig(
            context_window=100_000,
            model_name="claude-sonnet-4",
        )

        runtime = AgentRuntime(
            provider=mock_provider,
            tool_registry=tool_registry,
            config=config,
        )

        messages = [Message(role="user", content="Hello world")]
        response = Message(role="assistant", content="Hi there!")

        # Track a turn
        budget = await runtime.token_budget_tracker.track_turn(messages, response)

        assert budget.context_window == 100_000
        assert budget.total_tokens > 0
        assert budget.input_tokens > 0
        assert budget.output_tokens > 0

    async def test_token_budget_history(self, mock_provider, tool_registry):
        """Test token budget history tracking."""
        runtime = AgentRuntime(
            provider=mock_provider,
            tool_registry=tool_registry,
        )

        # Track multiple turns
        for i in range(5):
            messages = [Message(role="user", content=f"Message {i}")]
            response = Message(role="assistant", content=f"Response {i}")
            await runtime.token_budget_tracker.track_turn(messages, response)

        history = runtime.token_budget_tracker.get_budget_history()
        assert len(history) == 5

    def test_runtime_config_defaults(self):
        """Test runtime config default values."""
        config = AgentRuntimeConfig()

        assert config.context_window == 200_000
        assert config.model_name == "claude-sonnet-4"
        assert config.enable_compaction is True
        assert config.compaction_threshold == 0.75

    def test_runtime_config_custom_values(self):
        """Test runtime config with custom values."""
        config = AgentRuntimeConfig(
            context_window=100_000,
            model_name="gpt-4",
            enable_compaction=False,
            compaction_threshold=0.80,
        )

        assert config.context_window == 100_000
        assert config.model_name == "gpt-4"
        assert config.enable_compaction is False
        assert config.compaction_threshold == 0.80


class TestCompactionBehavior:
    """Tests for compaction behavior in runtime."""

    async def test_compaction_preserves_system_message(
        self, mock_provider, tool_registry
    ):
        """Test that compaction preserves system message."""
        config = AgentRuntimeConfig(
            enable_compaction=True,
            context_window=10_000,
            compaction_threshold=0.01,
        )

        runtime = AgentRuntime(
            provider=mock_provider,
            tool_registry=tool_registry,
            config=config,
        )

        # Create messages with system message
        messages = [
            Message(role="system", content="Important system prompt."),
        ]
        for i in range(30):
            messages.append(
                Message(
                    role="user" if i % 2 == 0 else "assistant",
                    content="x" * 1000,
                )
            )

        compacted, notice = await runtime._apply_compaction(messages)

        # System message should be preserved
        assert compacted[0].role == "system"
        assert compacted[0].content == "Important system prompt."

    async def test_compaction_preserves_recent_messages(
        self, mock_provider, tool_registry
    ):
        """Test that compaction preserves recent 10 messages."""
        config = AgentRuntimeConfig(
            enable_compaction=True,
            context_window=10_000,
            compaction_threshold=0.01,
        )

        runtime = AgentRuntime(
            provider=mock_provider,
            tool_registry=tool_registry,
            config=config,
        )

        # Create messages
        messages = [Message(role="system", content="System.")]
        for i in range(50):
            messages.append(
                Message(
                    role="user" if i % 2 == 0 else "assistant",
                    content=f"Message {i}" + ("x" * 1000),
                )
            )

        compacted, notice = await runtime._apply_compaction(messages)

        # Should preserve recent messages
        # Last message should be Message 49
        assert "Message 49" in compacted[-1].content
