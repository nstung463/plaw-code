"""History navigation and command completion."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from textual.suggester import Suggester
from tui.slash_registry import ALL_AUTOCOMPLETE_STRINGS


def _longest_common_prefix(strings: list[str]) -> str:
    """Return shared prefix of non-empty list (canonical slash commands)."""
    if not strings:
        return ""
    if len(strings) == 1:
        return strings[0]
    first = strings[0]
    for i in range(len(first)):
        ch = first[i]
        for other in strings[1:]:
            if i >= len(other) or other[i] != ch:
                return first[:i]
    return first


class History:
    """Simple command history with navigation."""

    def __init__(self, max_size: int = 100) -> None:
        self._items: list[str] = []
        self._max_size = max_size
        self._index = -1
        self._temp_current = ""

    def add(self, command: str) -> None:
        """Add command to history."""
        if not command.strip():
            return

        if self._items and self._items[-1] == command:
            return

        self._items.append(command)

        if len(self._items) > self._max_size:
            self._items.pop(0)

        self._index = -1
        self._temp_current = ""

    def navigate_up(self, current: str) -> str:
        """Navigate to previous command."""
        if not self._items:
            return current

        if self._index == -1:
            self._temp_current = current

        if self._index < len(self._items) - 1:
            self._index += 1

        return self._items[-(self._index + 1)]

    def navigate_down(self) -> str:
        """Navigate to next command."""
        if self._index <= 0:
            self._index = -1
            return self._temp_current

        self._index -= 1
        return self._items[-(self._index + 1)]

    def clear(self) -> None:
        """Clear history."""
        self._items.clear()
        self._index = -1
        self._temp_current = ""


class Completer:
    """Slash-command completer: Tab cycles when multiple matches."""

    def __init__(self) -> None:
        self._tab_cycle_key: str | None = None
        self._tab_cycle_index: int = 0

    def complete(self, partial: str) -> str:
        """Complete partial command (Tab)."""
        if not partial.startswith("/"):
            return partial

        key = partial.lower()
        matches = [cmd for cmd in ALL_AUTOCOMPLETE_STRINGS if cmd.startswith(key)]

        if not matches:
            return partial

        if len(matches) == 1:
            return matches[0]

        if key != self._tab_cycle_key:
            self._tab_cycle_key = key
            self._tab_cycle_index = 0

        picked = matches[self._tab_cycle_index % len(matches)]
        self._tab_cycle_index += 1
        return picked

    def get_matches(self, partial: str) -> list[str]:
        """Get all matching commands."""
        if not partial.startswith("/"):
            return []

        pl = partial.lower()
        return [cmd for cmd in ALL_AUTOCOMPLETE_STRINGS if cmd.startswith(pl)]


class SlashCommandSuggester(Suggester):
    """Ghost-text completion for slash commands (Input suggester)."""

    def __init__(self, commands: tuple[str, ...] | list[str] | None = None) -> None:
        super().__init__(use_cache=True, case_sensitive=False)
        self._commands = sorted(
            set(commands if commands is not None else ALL_AUTOCOMPLETE_STRINGS)
        )

    async def get_suggestion(self, value: str) -> str | None:
        # Value is casefolded by Suggester when case_sensitive is False.
        if not value.startswith("/"):
            return None

        matches = [c for c in self._commands if c.casefold().startswith(value)]
        if len(matches) == 1:
            return matches[0]
        if not matches:
            return None

        prefix = _longest_common_prefix(matches)
        if len(prefix) > len(value):
            return prefix
        return None


class SessionManager:
    """Simplified session manager."""

    def __init__(self, history_store: Any) -> None:
        self._history = history_store

    def list_sessions(self, limit: int = 20) -> list:
        """List recent sessions."""
        from dataclasses import dataclass
        from datetime import datetime

        @dataclass
        class SessionInfo:
            session_id: str
            last_activity: datetime
            message_count: int
            last_message: str

        sessions: list[SessionInfo] = []
        data_dir = Path(self._history.root)

        session_files = sorted(
            data_dir.glob("*.jsonl"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )

        for session_file in session_files[:limit]:
            session_id = session_file.stem
            messages = self._history.load(session_id)

            if not messages:
                continue

            last_msg = messages[-1]
            preview = last_msg.content[:60]
            if len(last_msg.content) > 60:
                preview += "..."

            sessions.append(
                SessionInfo(
                    session_id=session_id,
                    last_activity=last_msg.created_at,
                    message_count=len(messages),
                    last_message=preview,
                )
            )

        return sessions

    def format_session_list(self, sessions: list) -> str:
        """Format sessions for display."""
        if not sessions:
            return "No sessions found"

        lines = ["Recent Sessions:\n"]

        for i, session in enumerate(sessions, 1):
            ts = session.last_activity.strftime("%Y-%m-%d %H:%M")
            sid = session.session_id[:8]
            lines.append(f"  {i}. {sid} - {ts} ({session.message_count} msgs)")
            lines.append(f"      {session.last_message}")

        lines.append("\nUse /resume <id> to resume a session")

        return "\n".join(lines)

    def resume_session(self, session_id: str) -> tuple[bool, str]:
        """Resume a session."""
        messages = self._history.load(session_id)

        if not messages:
            return False, f"Session not found: {session_id}"

        return (
            True,
            f"Resumed session {session_id[:8]} ({len(messages)} messages loaded)",
        )

    def find_session(self, partial_id: str) -> str | None:
        """Find session by partial ID."""
        data_dir = Path(self._history.root)
        session_files = list(data_dir.glob("*.jsonl"))

        for session_file in session_files:
            if session_file.stem == partial_id:
                return session_file.stem

        matches = [
            session_file.stem
            for session_file in session_files
            if session_file.stem.startswith(partial_id)
        ]

        if len(matches) == 1:
            return matches[0]

        return None
