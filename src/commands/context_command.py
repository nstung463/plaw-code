"""Context window usage visualization command."""

from __future__ import annotations

from typing import Any, Callable

from commands.models import Command


def _usage_bar(ratio: float, width: int = 30) -> str:
    filled = int(ratio * width)
    bar = "█" * filled + "░" * (width - filled)
    return f"[{bar}]"


def handle_context(
    args: str, context: dict[str, Any], on_done: Callable[[str | None], None]
) -> None:
    budget = context.get("token_budget")
    if budget is None:
        on_done("No token data yet. Send a message first.")
        return

    pct = budget.usage_ratio * 100
    bar = _usage_bar(budget.usage_ratio)
    remaining = budget.context_window - budget.total_tokens

    lines = [
        "Context Window Usage:",
        f"  Total used:     {budget.total_tokens:>10,}",
        f"  Input tokens:   {budget.input_tokens:>10,}",
        f"  Output tokens:  {budget.output_tokens:>10,}",
        f"  Context window: {budget.context_window:>10,}",
        f"  Remaining:      {remaining:>10,}",
        f"  Usage:          {pct:>9.1f}%",
        "",
        f"  {bar}  {pct:.1f}%",
    ]
    on_done("\n".join(lines))


COMMAND = Command(
    name="context",
    description="Show context window usage breakdown",
    handler=handle_context,
)
