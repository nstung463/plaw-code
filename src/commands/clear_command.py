"""Clear conversation command."""

from __future__ import annotations

from typing import Any, Callable

from commands.models import Command


def handle_clear(
    args: str, context: dict[str, Any], on_done: Callable[[str | None], None]
) -> None:
    clear_fn = context.get("clear_messages")
    if clear_fn is not None:
        clear_fn()
    on_done("Conversation cleared.")


COMMAND = Command(
    name="clear",
    description="Clear the conversation transcript",
    handler=handle_clear,
)
