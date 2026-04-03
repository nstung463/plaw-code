from __future__ import annotations

from typing import Any, Callable

from commands.models import Command
from commands.router import COMMON_INFO_ARGS


AVAILABLE_MODELS = [
    "claude-opus-4",
    "claude-sonnet-4",
    "claude-3-5-sonnet-latest",
    "claude-3-opus-latest",
]


def handle_model(
    args: str, context: dict[str, Any], on_done: Callable[[str | None], None]
) -> None:
    if args.strip() in COMMON_INFO_ARGS:
        current = context.get("current_model", "unknown")
        on_done(f"Current model: {current}")
        return

    if args.strip():
        model = args.strip()
        if model in AVAILABLE_MODELS:
            context["current_model"] = model
            on_done(f"Model set to {model}")
        else:
            on_done(
                f"Unknown model: {model}\nAvailable models: {', '.join(AVAILABLE_MODELS)}"
            )
        return

    current = context.get("current_model", AVAILABLE_MODELS[0])
    lines = [
        "Available models:",
    ]
    for m in AVAILABLE_MODELS:
        marker = " (current)" if m == current else ""
        lines.append(f"  {m}{marker}")
    lines.append("")
    lines.append(f"Usage: /model <model-name>")
    on_done("\n".join(lines))


COMMAND = Command(
    name="model",
    description="Show or select model",
    aliases=["models"],
    handler=handle_model,
)
