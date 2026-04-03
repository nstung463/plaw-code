"""Tests for auto-compaction system."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from core.compaction import (
    CompactionMiddleware,
    CompactionResult,
    ReactiveCompactStrategy,
    TokenCounter,
)
from models.messages import Message


@pytest.fixture
def token_counter():
    """Create token counter for tests."""
    return TokenCounter()


@pytest.fixture
def mock_provider():
    """Create mock provider for summarization."""
    provider = MagicMock()
    chat_model = AsyncMock()
    chat_model.ainvoke = AsyncMock(
        return_value=MagicMock(
            content="Summary of conversation history."
        )
    )
    provider.get_chat_model.return_value = chat_model
    return provider


def create_dummy_messages(count: int, tokens_each: int = 100) -> list[Message]:
    """Create dummy messages for testing.

    Args:
        count: Number of messages to create
        tokens_each: Approximate tokens per message

    Returns:
        List of dummy messages
    """
    messages = [
        Message(
            role="system",
            content="You are plaw-code assistant.",
        )
    ]

    # Create alternating user/assistant messages
    for i in range(count - 1):
        role = "user" if i % 2 == 0 else "assistant"
        # Create content with ~tokens_each tokens (1 token ≈ 4 chars)
        content = f"Message {i}: " + ("x" * (tokens_each * 4))
        messages.append(Message(role=role, content=content))

    return messages


class TestTokenCounter:
    """Tests for TokenCounter."""

    def test_count_messages_basic(self, token_counter):
        """Test basic token counting."""
        messages = [
            Message(role="user", content="Hello world"),
            Message(role="assistant", content="Hi there!"),
        ]

        count = token_counter.count_messages(messages)
        assert count > 0
        assert count < 100  # Should be small for short messages

    def test_count_messages_with_tool_calls(self, token_counter):
        """Test counting messages with tool calls."""
        messages = [
            Message(
                role="assistant",
                content="Let me search for that.",
                metadata={
                    "tool_calls": [
                        {
                            "id": "call_1",
                            "name": "WebSearch",
                            "args": {"query": "test"},
                        }
                    ]
                },
            )
        ]

        count = token_counter.count_messages(messages)
        assert count > 0

    def test_detect_provider_openai(self, token_counter):
        """Test provider detection for OpenAI."""
        provider = token_counter._detect_provider("gpt-4")
        assert provider == "openai"

    def test_detect_provider_claude(self, token_counter):
        """Test provider detection for Claude."""
        provider = token_counter._detect_provider("claude-sonnet-4")
        assert provider == "claude"

    def test_detect_provider_gemini(self, token_counter):
        """Test provider detection for Gemini."""
        provider = token_counter._detect_provider("gemini-pro")
        assert provider == "gemini"


class TestReactiveCompactStrategy:
    """Tests for ReactiveCompactStrategy."""

    @pytest.mark.asyncio
    async def test_compact_preserves_system_and_recent(self, mock_provider):
        """Test that compaction preserves system message and recent N."""
        strategy = ReactiveCompactStrategy(provider=mock_provider)

        messages = create_dummy_messages(count=21, tokens_each=100)

        compacted = await strategy.compact(
            messages=messages,
            preserve_recent=10,
            target_tokens=50_000,
        )

        # Should have: system + summary + 10 recent = 12 messages
        assert len(compacted) == 12
        assert compacted[0].role == "system"
        assert "[COMPACTED HISTORY]" in compacted[1].content
        assert compacted[-1].content.startswith("Message 19:")

    @pytest.mark.asyncio
    async def test_compact_with_few_messages(self, mock_provider):
        """Test that compaction skips when too few messages."""
        strategy = ReactiveCompactStrategy(provider=mock_provider)

        messages = create_dummy_messages(count=11, tokens_each=100)

        compacted = await strategy.compact(
            messages=messages,
            preserve_recent=10,
            target_tokens=50_000,
        )

        # Should return unchanged (not enough to compact)
        assert len(compacted) == len(messages)

    @pytest.mark.asyncio
    async def test_summarize_messages(self, mock_provider):
        """Test message summarization."""
        strategy = ReactiveCompactStrategy(provider=mock_provider)

        messages = create_dummy_messages(count=10, tokens_each=100)[1:]  # Skip system

        summary = await strategy._summarize_messages(messages)

        assert isinstance(summary, str)
        assert len(summary) > 0
        mock_provider.get_chat_model().ainvoke.assert_called_once()


class TestCompactionMiddleware:
    """Tests for CompactionMiddleware."""

    @pytest.mark.asyncio
    async def test_should_compact_when_threshold_exceeded(self, mock_provider):
        """Test that compaction triggers at 75% usage."""
        strategy = ReactiveCompactStrategy(provider=mock_provider)
        middleware = CompactionMiddleware(
            strategy=strategy,
            threshold=0.75,
        )

        # Create messages that total ~75k tokens (for 100k context window)
        messages = create_dummy_messages(count=200, tokens_each=375)

        should_compact = await middleware.should_compact(
            messages=messages,
            context_window=100_000,
        )

        assert should_compact is True

    @pytest.mark.asyncio
    async def test_should_not_compact_below_threshold(self, mock_provider):
        """Test that compaction doesn't trigger below threshold."""
        strategy = ReactiveCompactStrategy(provider=mock_provider)
        middleware = CompactionMiddleware(
            strategy=strategy,
            threshold=0.75,
        )

        # Create messages that total ~50k tokens (for 100k context window)
        messages = create_dummy_messages(count=100, tokens_each=500)

        should_compact = await middleware.should_compact(
            messages=messages,
            context_window=100_000,
        )

        assert should_compact is False

    @pytest.mark.asyncio
    async def test_compact_messages_reduces_token_count(self, mock_provider):
        """Test that compaction actually reduces token count."""
        strategy = ReactiveCompactStrategy(provider=mock_provider)
        middleware = CompactionMiddleware(
            strategy=strategy,
            threshold=0.75,
            preserve_recent=10,
        )

        # Create messages that exceed threshold
        messages = create_dummy_messages(count=200, tokens_each=375)

        compacted, result = await middleware.compact_messages(
            messages=messages,
            context_window=100_000,
        )

        # Should have compacted
        assert result is not None
        assert isinstance(result, CompactionResult)
        assert result.compacted_count < result.original_count
        assert result.tokens_after < result.tokens_before

        # Should reduce by significant amount
        assert result.reduction_ratio > 0.4  # At least 40% reduction

    @pytest.mark.asyncio
    async def test_compact_messages_returns_none_when_no_compaction(self, mock_provider):
        """Test that no result when compaction not needed."""
        strategy = ReactiveCompactStrategy(provider=mock_provider)
        middleware = CompactionMiddleware(
            strategy=strategy,
            threshold=0.75,
        )

        # Create messages below threshold
        messages = create_dummy_messages(count=10, tokens_each=100)

        compacted, result = await middleware.compact_messages(
            messages=messages,
            context_window=100_000,
        )

        # Should not have compacted
        assert result is None
        assert len(compacted) == len(messages)


class TestCompactionResult:
    """Tests for CompactionResult."""

    def test_reduction_ratio(self):
        """Test reduction ratio calculation."""
        result = CompactionResult(
            original_count=100,
            compacted_count=50,
            tokens_before=10_000,
            tokens_after=5_000,
            summary_length=500,
        )

        assert result.reduction_ratio == 0.5  # 50% reduction

    def test_compression_ratio(self):
        """Test compression ratio calculation."""
        result = CompactionResult(
            original_count=100,
            compacted_count=50,
            tokens_before=10_000,
            tokens_after=2_500,
            summary_length=500,
        )

        assert result.compression_ratio == 0.25  # 25% of original

    def test_str_representation(self):
        """Test string representation."""
        result = CompactionResult(
            original_count=100,
            compacted_count=12,
            tokens_before=10_000,
            tokens_after=3_000,
            summary_length=500,
        )

        result_str = str(result)
        assert "100 → 12 messages" in result_str
        assert "10,000 → 3,000 tokens" in result_str
        assert "70.0% reduction" in result_str
