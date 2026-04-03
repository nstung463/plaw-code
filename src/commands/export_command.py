"""Conversation export command."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from commands.models import Command


def handle_export(
    args: str, context: dict[str, Any], on_done: Callable[[str | None], None]
) -> None:
    session_id = context.get("session_id")
    history_store = context.get("history_store")
    workspace_root = context.get("workspace_root", Path.cwd())

    if not session_id:
        on_done("No active session to export.")
        return
    if history_store is None:
        on_done("History store not available.")
        return

    messages = history_store.load(session_id)
    if not messages:
        on_done("No messages in current session.")
        return

    timestamp = datetime.now().strftime("%Y-%m-%d-%H%M")
    filename = f"claude-export-{timestamp}.txt"
    output_path = Path(workspace_root) / filename

    lines = [
        "=== plaw-code Export ===",
        f"Session: {session_id}",
        f"Date:    {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"Messages: {len(messages)}",
        "",
    ]

    for msg in messages:
        role_label = {"user": "[User]", "assistant": "[Assistant]"}.get(
            msg.role, f"[{msg.role.title()}]"
        )
        lines.append(role_label)
        lines.append(str(msg.content))
        lines.append("")

    output_path.write_text("\n".join(lines), encoding="utf-8")
    on_done(f"Exported {len(messages)} messages to: {filename}")


COMMAND = Command(
    name="export",
    description="Export conversation to a .txt file",
    handler=handle_export,
)
