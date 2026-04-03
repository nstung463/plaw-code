"""Session metadata management commands."""

from __future__ import annotations

from typing import Any, Callable

from commands.models import Command


def handle_session(
    args: str, context: dict[str, Any], on_done: Callable[[str | None], None]
) -> None:
    parts = args.strip().split(maxsplit=1)
    subcommand = parts[0].lower() if parts else "list"
    rest = parts[1].strip() if len(parts) > 1 else ""

    metadata_store = context.get("metadata_store")
    session_id = context.get("session_id")

    if subcommand == "list":
        if metadata_store is None:
            on_done("No session metadata store available.")
            return
        sessions = metadata_store.list_all()
        if not sessions:
            on_done("No sessions found.")
            return
        lines = [f"Recent Sessions ({len(sessions)} total):"]
        for s in sessions[:10]:
            title = s.title or s.session_id[:12]
            tags_str = f"  [{', '.join(s.tags)}]" if s.tags else ""
            updated = s.updated_at.strftime("%Y-%m-%d %H:%M")
            lines.append(f"  {title}{tags_str}  ({updated}, {s.message_count} messages)")
        on_done("\n".join(lines))
        return

    if subcommand == "rename":
        if not rest:
            on_done("Usage: /session rename <new title>")
            return
        if metadata_store is None or not session_id:
            on_done("No active session.")
            return
        metadata_store.rename(session_id, rest)
        on_done(f"Session renamed to: {rest}")
        return

    if subcommand == "tag":
        if not rest:
            on_done("Usage: /session tag <tag1> [tag2 ...]")
            return
        if metadata_store is None or not session_id:
            on_done("No active session.")
            return
        new_tags = rest.split()
        metadata_store.add_tags(session_id, new_tags)
        on_done(f"Tags added: {', '.join(new_tags)}")
        return

    on_done(
        f"Unknown subcommand: {subcommand}\n"
        "Usage: /session [list|rename <title>|tag <tag...>]"
    )


COMMAND = Command(
    name="session",
    description="Manage sessions: /session [list|rename <title>|tag <tag...>]",
    handler=handle_session,
)
