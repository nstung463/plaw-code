"""Compaction middleware that wraps message handling."""

from __future__ import annotations

from typing import TYPE_CHECKING

from models.messages import Message

from .models import CompactionResult
from .token_counter import TokenCounter

if TYPE_CHECKING:
    from .strategies import CompactionStrategy


class CompactionMiddleware:
    """Middleware that auto-compacts messages when approaching token limits."""

    def __init__(
        self,
        strategy: CompactionStrategy,
        threshold: float = 0.75,
        preserve_recent: int = 10,
    ) -> None:
        """Initialize compaction middleware.

        Args:
            strategy: Compaction strategy to use
            threshold: Context window usage ratio to trigger compaction (default 0.75)
            preserve_recent: Number of recent messages to preserve (default 10)
        """
        self.strategy = strategy
        self.threshold = threshold
        self.preserve_recent = preserve_recent
        self.token_counter = TokenCounter()

    async def should_compact(
        self,
        messages: list[Message],
        context_window: int,
        model: str = "claude-sonnet-4",
    ) -> bool:
        """Check if compaction is needed.

        Args:
            messages: Current message list
            context_window: Maximum context window size
            model: Model name for token counting

        Returns:
            True if compaction should be triggered
        """
        total_tokens = self.token_counter.count_messages(messages, model)
        usage_ratio = total_tokens / context_window if context_window > 0 else 0
        return usage_ratio >= self.threshold

    async def compact_messages(
        self,
        messages: list[Message],
        context_window: int,
        model: str = "claude-sonnet-4",
    ) -> tuple[list[Message], CompactionResult | None]:
        """Compact messages if needed.

        Args:
            messages: Current message list
            context_window: Maximum context window size
            model: Model name for token counting

        Returns:
            Tuple of (compacted messages, compaction result or None)
        """
        # Check if compaction is needed
        if not await self.should_compact(messages, context_window, model):
            return messages, None

        # Count tokens before compaction
        tokens_before = self.token_counter.count_messages(messages, model)

        # Compact using strategy
        target_tokens = int(context_window * 0.5)  # Compact to 50%
        compacted = await self.strategy.compact(
            messages=messages,
            preserve_recent=self.preserve_recent,
            target_tokens=target_tokens,
        )

        # Count tokens after compaction
        tokens_after = self.token_counter.count_messages(compacted, model)

        # Calculate summary length
        summary_length = 0
        for msg in compacted:
            if msg.role == "assistant" and "[COMPACTED HISTORY]" in msg.content:
                summary_length = len(msg.content)
                break

        # Create result
        result = CompactionResult(
            original_count=len(messages),
            compacted_count=len(compacted),
            tokens_before=tokens_before,
            tokens_after=tokens_after,
            summary_length=summary_length,
        )

        return compacted, result
