"""Tests for token budget tracking."""

from __future__ import annotations

import pytest

from core.token_budget import TokenBudget, TokenBudgetTracker
from models.messages import Message


class TestTokenBudget:
    """Tests for TokenBudget."""

    def test_usage_ratio(self):
        """Test usage ratio calculation."""
        budget = TokenBudget(
            context_window=100_000,
            input_tokens=50_000,
            output_tokens=25_000,
            total_tokens=75_000,
        )

        assert budget.usage_ratio == 0.75

    def test_usage_ratio_zero_context(self):
        """Test usage ratio with zero context window."""
        budget = TokenBudget(
            context_window=0,
            input_tokens=1000,
            output_tokens=500,
            total_tokens=1500,
        )

        assert budget.usage_ratio == 0.0

    def test_remaining(self):
        """Test remaining tokens calculation."""
        budget = TokenBudget(
            context_window=100_000,
            input_tokens=50_000,
            output_tokens=25_000,
            total_tokens=75_000,
        )

        assert budget.remaining == 25_000

    def test_remaining_negative(self):
        """Test remaining is zero when over budget."""
        budget = TokenBudget(
            context_window=100_000,
            input_tokens=80_000,
            output_tokens=30_000,
            total_tokens=110_000,
        )

        assert budget.remaining == 0

    def test_should_warn(self):
        """Test warning threshold."""
        # Below threshold
        budget1 = TokenBudget(
            context_window=100_000,
            input_tokens=50_000,
            output_tokens=15_000,
            total_tokens=65_000,
        )
        assert budget1.should_warn is False

        # Above threshold (>70%)
        budget2 = TokenBudget(
            context_window=100_000,
            input_tokens=55_000,
            output_tokens=20_000,
            total_tokens=75_000,
        )
        assert budget2.should_warn is True

    def test_should_compact(self):
        """Test compaction threshold."""
        # Below threshold
        budget1 = TokenBudget(
            context_window=100_000,
            input_tokens=50_000,
            output_tokens=20_000,
            total_tokens=70_000,
        )
        assert budget1.should_compact is False

        # Above threshold (>75%)
        budget2 = TokenBudget(
            context_window=100_000,
            input_tokens=55_000,
            output_tokens=25_000,
            total_tokens=80_000,
        )
        assert budget2.should_compact is True

    def test_str_representation(self):
        """Test string representation."""
        budget = TokenBudget(
            context_window=100_000,
            input_tokens=50_000,
            output_tokens=25_000,
            total_tokens=75_000,
        )

        budget_str = str(budget)
        assert "75,000 / 100,000" in budget_str
        assert "75.0%" in budget_str


class TestTokenBudgetTracker:
    """Tests for TokenBudgetTracker."""

    @pytest.mark.asyncio
    async def test_track_turn(self):
        """Test tracking a single turn."""
        tracker = TokenBudgetTracker(
            context_window=100_000,
            model="claude-sonnet-4",
        )

        messages = [
            Message(role="user", content="Hello world"),
        ]
        response = Message(role="assistant", content="Hi there!")

        budget = await tracker.track_turn(messages, response)

        assert isinstance(budget, TokenBudget)
        assert budget.context_window == 100_000
        assert budget.input_tokens > 0
        assert budget.output_tokens > 0
        assert budget.total_tokens == budget.input_tokens + budget.output_tokens

    @pytest.mark.asyncio
    async def test_track_multiple_turns(self):
        """Test tracking multiple turns."""
        tracker = TokenBudgetTracker(context_window=100_000)

        # Track 5 turns
        for i in range(5):
            messages = [
                Message(role="user", content=f"Message {i}"),
            ]
            response = Message(role="assistant", content=f"Response {i}")
            await tracker.track_turn(messages, response)

        assert len(tracker.budgets) == 5

    @pytest.mark.asyncio
    async def test_get_current_budget(self):
        """Test getting current budget."""
        tracker = TokenBudgetTracker(context_window=100_000)

        # No budgets yet
        assert tracker.get_current_budget() is None

        # Add some budgets
        messages = [Message(role="user", content="Hello")]
        response = Message(role="assistant", content="Hi")
        budget = await tracker.track_turn(messages, response)

        current = tracker.get_current_budget()
        assert current is not None
        assert current.total_tokens == budget.total_tokens

    @pytest.mark.asyncio
    async def test_get_budget_history(self):
        """Test getting budget history."""
        tracker = TokenBudgetTracker(context_window=100_000)

        # Track 3 turns
        for i in range(3):
            messages = [Message(role="user", content=f"Message {i}")]
            response = Message(role="assistant", content=f"Response {i}")
            await tracker.track_turn(messages, response)

        history = tracker.get_budget_history()
        assert len(history) == 3
        assert all(isinstance(b, TokenBudget) for b in history)

    def test_detect_provider_openai(self):
        """Test provider detection for OpenAI."""
        tracker = TokenBudgetTracker(
            context_window=100_000,
            model="gpt-4-turbo",
        )
        assert tracker._detect_provider() == "openai"

    def test_detect_provider_claude(self):
        """Test provider detection for Claude."""
        tracker = TokenBudgetTracker(
            context_window=200_000,
            model="claude-sonnet-4",
        )
        assert tracker._detect_provider() == "claude"

    def test_detect_provider_gemini(self):
        """Test provider detection for Gemini."""
        tracker = TokenBudgetTracker(
            context_window=100_000,
            model="gemini-1.5-pro",
        )
        assert tracker._detect_provider() == "gemini"
