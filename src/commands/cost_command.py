"""Token usage and cost display command."""

from __future__ import annotations

from typing import Any, Callable

from commands.models import Command

# USD per million tokens (input, output)
_PRICING: dict[str, tuple[float, float]] = {
    "claude-opus-4":       (15.0, 75.0),
    "claude-opus-4-5":     (15.0, 75.0),
    "claude-sonnet-4":     (3.0,  15.0),
    "claude-sonnet-4-5":   (3.0,  15.0),
    "claude-sonnet-4-6":   (3.0,  15.0),
    "claude-haiku-4":      (0.8,   4.0),
    "claude-haiku-4-5":    (0.8,   4.0),
}
_DEFAULT_PRICING = (3.0, 15.0)


def _get_pricing(model: str) -> tuple[float, float]:
    model_lower = model.lower()
    for key, pricing in _PRICING.items():
        if key in model_lower:
            return pricing
    return _DEFAULT_PRICING


def handle_cost(
    args: str, context: dict[str, Any], on_done: Callable[[str | None], None]
) -> None:
    budget = context.get("token_budget")
    model = context.get("current_model", "unknown")

    if budget is None:
        on_done("No token data yet. Send a message first.")
        return

    input_price, output_price = _get_pricing(model)
    input_cost = (budget.input_tokens / 1_000_000) * input_price
    output_cost = (budget.output_tokens / 1_000_000) * output_price
    total_cost = input_cost + output_cost
    pct = budget.usage_ratio * 100

    lines = [
        "Token Usage:",
        f"  Input tokens:   {budget.input_tokens:>10,}",
        f"  Output tokens:  {budget.output_tokens:>10,}",
        f"  Total tokens:   {budget.total_tokens:>10,}",
        f"  Context window: {budget.context_window:>10,}  ({pct:.1f}% used)",
        "",
        f"Estimated cost ({model}):",
        f"  Input:  ${input_cost:.4f}",
        f"  Output: ${output_cost:.4f}",
        f"  Total:  ${total_cost:.4f}",
        "",
        "(Estimates only. Actual billing may differ.)",
    ]
    on_done("\n".join(lines))


COMMAND = Command(
    name="cost",
    description="Show token usage and estimated cost",
    handler=handle_cost,
)
