"""Action handlers for TUI keybindings."""

from __future__ import annotations

from session.history_store import SessionHistoryStore
from tui.history import Completer, History


class ActionHandler:
    """Handles TUI actions from keybindings."""

    def __init__(self, history_store: SessionHistoryStore) -> None:
        self._history = History()
        self._completer = Completer()

    def record_submitted_line(self, line: str) -> None:
        """Append a submitted line to in-session history (Up/Down)."""
        self._history.add(line)

    def history_up(self, current: str) -> str:
        """Navigate history up."""
        return self._history.navigate_up(current)

    def history_down(self) -> str:
        """Navigate history down."""
        return self._history.navigate_down()

    def complete(self, partial: str) -> str:
        """Complete command."""
        return self._completer.complete(partial)

    def cancel(self, exit_callback: callable) -> bool:
        """Handle cancel action.

        Returns:
            True if cancelled, False to exit
        """
        exit_callback()
        return False
