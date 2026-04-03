from __future__ import annotations

from typing import Any, Callable

from commands.models import Command


def handle_resume(
    args: str, context: dict[str, Any], on_done: Callable[[str | None], None]
) -> None:
    if not args.strip():
        on_done("Usage: /resume <session_id>\nResume a previous session by its ID.")
        return

    session_id = args.strip()
    history_store = context.get("history_store")
    if not history_store:
        on_done(f"Resuming session {session_id}...")
        return

    try:
        messages = history_store.load(session_id)
        if messages:
            context["resume_session_id"] = session_id
            lines = [f"Resuming session {session_id} with {len(messages)} messages:"]
            for message in messages:
                lines.append(f"{message.role}: {message.content}")
            on_done("\n".join(lines))
        else:
            on_done(f"Session {session_id} not found or empty.")
    except Exception as e:
        on_done(f"Error resuming session: {e}")


COMMAND = Command(
    name="resume",
    description="Resume a previous session",
    aliases=["replay"],
    handler=handle_resume,
)
