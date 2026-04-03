from __future__ import annotations

from typing import Any, Callable

from commands.models import Command
from commands.router import COMMON_HELP_ARGS


def handle_help(
    args: str, context: dict[str, Any], on_done: Callable[[str | None], None]
) -> None:
    if args.strip() in COMMON_HELP_ARGS:
        on_done(
            "Usage: /help [command]\nList available commands or show help for a specific command."
        )
        return

    registry = context.get("registry")
    if not registry:
        on_done("Error: registry not found in context")
        return

    commands = registry.get_visible()
    if not commands:
        on_done("No commands available.")
        return

    lines = ["Available commands:", ""]
    for cmd in commands:
        lines.append(f"  /{cmd.name} - {cmd.description}")

    on_done("\n".join(lines))


COMMAND = Command(
    name="help",
    description="Show available commands",
    aliases=["?"],
    handler=handle_help,
)
