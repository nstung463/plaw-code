"""Data models for compaction system."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CompactionResult:
    """Result of a compaction operation."""

    original_count: int
    compacted_count: int
    tokens_before: int
    tokens_after: int
    summary_length: int

    @property
    def reduction_ratio(self) -> float:
        """Percentage of tokens reduced."""
        if self.tokens_before == 0:
            return 0.0
        return (self.tokens_before - self.tokens_after) / self.tokens_before

    @property
    def compression_ratio(self) -> float:
        """Ratio of compressed to original size."""
        if self.tokens_before == 0:
            return 1.0
        return self.tokens_after / self.tokens_before

    def __str__(self) -> str:
        """Human-readable compaction summary."""
        reduction_pct = self.reduction_ratio * 100
        return (
            f"Compacted {self.original_count} → {self.compacted_count} messages "
            f"({self.tokens_before:,} → {self.tokens_after:,} tokens, "
            f"{reduction_pct:.1f}% reduction)"
        )
