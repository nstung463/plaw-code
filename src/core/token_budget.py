"""Token budget tracking for context window management."""

from __future__ import annotations

from dataclasses import dataclass

from models.messages import Message

from .compaction.token_counter import TokenCounter


@dataclass(frozen=True)
class TokenBudget:
    """Track token usage within context window."""

    context_window: int
    input_tokens: int
    output_tokens: int
    total_tokens: int

    @property
    def usage_ratio(self) -> float:
        """Percentage of context window used."""
        if self.context_window == 0:
            return 0.0
        return self.total_tokens / self.context_window

    @property
    def remaining(self) -> int:
        """Tokens remaining in budget."""
        return max(0, self.context_window - self.total_tokens)

    @property
    def should_warn(self) -> bool:
        """True if approaching limit (>70%)."""
        return self.usage_ratio > 0.70

    @property
    def should_compact(self) -> bool:
        """True if should trigger compaction (>75%)."""
        return self.usage_ratio > 0.75

    def __str__(self) -> str:
        """Human-readable budget display."""
        usage_pct = self.usage_ratio * 100
        return (
            f"Token Budget: {self.total_tokens:,} / {self.context_window:,} "
            f"({usage_pct:.1f}%)"
        )


class TokenBudgetTracker:
    """Track token usage across conversation."""

    def __init__(self, context_window: int, model: str = "claude-sonnet-4") -> None:
        """Initialize budget tracker.

        Args:
            context_window: Maximum context window size
            model: Model name for token counting
        """
        self.context_window = context_window
        self.model = model
        self.token_counter = TokenCounter()
        self.budgets: list[TokenBudget] = []

    async def track_turn(
        self,
        messages: list[Message],
        response: Message,
    ) -> TokenBudget:
        """Track token usage for a single turn.

        Args:
            messages: Input messages
            response: Assistant response

        Returns:
            Token budget for this turn
        """
        input_tokens = self.token_counter.count_messages(messages, self.model)
        provider = self._detect_provider()
        output_tokens = self.token_counter.count_message_tokens(response, provider)
        total_tokens = input_tokens + output_tokens

        budget = TokenBudget(
            context_window=self.context_window,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=total_tokens,
        )

        self.budgets.append(budget)
        return budget

    def get_current_budget(self) -> TokenBudget | None:
        """Get latest budget snapshot.

        Returns:
            Most recent token budget, or None if no turns tracked
        """
        return self.budgets[-1] if self.budgets else None

    def get_budget_history(self) -> list[TokenBudget]:
        """Get full budget history.

        Returns:
            List of all token budgets
        """
        return self.budgets.copy()

    def _detect_provider(self) -> str:
        """Detect provider from model name.

        Returns:
            Provider name (claude, openai, gemini)
        """
        model_lower = self.model.lower()
        if "gpt" in model_lower or "openai" in model_lower:
            return "openai"
        elif "gemini" in model_lower or "google" in model_lower:
            return "gemini"
        else:
            return "claude"
