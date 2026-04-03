"""Session management - delegates to history.SessionManager."""

from __future__ import annotations

from session.history_store import SessionHistoryStore
from tui.history import SessionManager


def get_session_manager(history_store: SessionHistoryStore) -> SessionManager:
    """Get a session manager instance."""
    return SessionManager(history_store)
