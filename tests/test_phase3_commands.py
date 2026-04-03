"""Tests for Phase 3 — /context, /summary, /session commands."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

from commands.context_command import handle_context, COMMAND as context_command
from commands.summary_command import handle_summary, COMMAND as summary_command
from commands.session_command import handle_session, COMMAND as session_command
from commands.factory import create_default_registry
from session.metadata import SessionMetadata
from session.metadata_store import SessionMetadataStore


# ------------------------------------------------------------------ #
# Helpers                                                              #
# ------------------------------------------------------------------ #

def _budget(
    input_tokens: int = 1000,
    output_tokens: int = 500,
    total_tokens: int = 1500,
    context_window: int = 10000,
) -> MagicMock:
    b = MagicMock()
    b.input_tokens = input_tokens
    b.output_tokens = output_tokens
    b.total_tokens = total_tokens
    b.context_window = context_window
    b.usage_ratio = total_tokens / context_window
    return b


# ------------------------------------------------------------------ #
# /context                                                             #
# ------------------------------------------------------------------ #

class TestContextCommand:
    def test_no_budget_returns_message(self):
        output: list[str] = []
        handle_context("", {}, output.append)
        assert output
        assert "No token data" in output[0]

    def test_shows_usage_stats(self):
        output: list[str] = []
        handle_context("", {"token_budget": _budget()}, output.append)
        assert output
        assert "1,500" in output[0]  # total_tokens formatted
        assert "10,000" in output[0]  # context_window
        assert "15.0%" in output[0]  # usage pct

    def test_shows_progress_bar(self):
        output: list[str] = []
        handle_context("", {"token_budget": _budget()}, output.append)
        assert "█" in output[0] or "░" in output[0]

    def test_command_metadata(self):
        assert context_command.name == "context"
        assert context_command.handler is handle_context


# ------------------------------------------------------------------ #
# /summary                                                             #
# ------------------------------------------------------------------ #

class TestSummaryCommand:
    def test_no_history_store_returns_message(self):
        output: list[str] = []
        handle_summary("", {}, output.append)
        assert output
        assert "No active session" in output[0]

    def test_empty_session_returns_message(self):
        store = MagicMock()
        store.load.return_value = []
        output: list[str] = []
        handle_summary("", {"history_store": store, "session_id": "s1"}, output.append)
        assert output
        assert "No conversation" in output[0]

    def test_fallback_without_provider(self):
        from models.messages import Message

        store = MagicMock()
        store.load.return_value = [
            Message(role="user", content="Hello"),
            Message(role="assistant", content="Hi there"),
        ]
        output: list[str] = []
        handle_summary(
            "",
            {"history_store": store, "session_id": "s1", "provider": None},
            output.append,
        )
        assert output
        assert "Summary" in output[0]

    def test_command_metadata(self):
        assert summary_command.name == "summary"
        assert summary_command.handler is handle_summary


# ------------------------------------------------------------------ #
# /session                                                             #
# ------------------------------------------------------------------ #

class TestSessionCommand:
    def test_list_no_metadata_store(self):
        output: list[str] = []
        handle_session("list", {}, output.append)
        assert output
        assert "No session metadata" in output[0]

    def test_list_empty(self, tmp_path: Path):
        store = SessionMetadataStore(tmp_path)
        output: list[str] = []
        handle_session("list", {"metadata_store": store}, output.append)
        assert output
        assert "No sessions" in output[0]

    def test_list_shows_sessions(self, tmp_path: Path):
        store = SessionMetadataStore(tmp_path)
        store.save(SessionMetadata(session_id="s1", title="My Project"))
        output: list[str] = []
        handle_session("list", {"metadata_store": store}, output.append)
        assert output
        assert "My Project" in output[0]

    def test_rename_without_session_id(self, tmp_path: Path):
        store = SessionMetadataStore(tmp_path)
        output: list[str] = []
        handle_session("rename New Title", {"metadata_store": store}, output.append)
        assert output
        assert "No active session" in output[0]

    def test_rename_current_session(self, tmp_path: Path):
        store = SessionMetadataStore(tmp_path)
        store.save(SessionMetadata(session_id="s1"))
        output: list[str] = []
        handle_session(
            "rename My New Title",
            {"metadata_store": store, "session_id": "s1"},
            output.append,
        )
        assert output
        assert "renamed" in output[0].lower()
        assert store.load("s1").title == "My New Title"

    def test_tag_adds_tags(self, tmp_path: Path):
        store = SessionMetadataStore(tmp_path)
        store.save(SessionMetadata(session_id="s1"))
        output: list[str] = []
        handle_session(
            "tag python testing",
            {"metadata_store": store, "session_id": "s1"},
            output.append,
        )
        assert output
        meta = store.load("s1")
        assert meta is not None
        assert "python" in meta.tags
        assert "testing" in meta.tags

    def test_unknown_subcommand(self):
        output: list[str] = []
        handle_session("unknowncmd", {}, output.append)
        assert output
        assert "Unknown subcommand" in output[0]

    def test_command_metadata(self):
        assert session_command.name == "session"
        assert session_command.handler is handle_session


# ------------------------------------------------------------------ #
# Factory registration                                                 #
# ------------------------------------------------------------------ #

class TestFactoryRegistration:
    def test_context_and_summary_in_registry(self):
        registry = create_default_registry()
        names = [c.name for c in registry.list_all()]
        assert "context" in names
        assert "summary" in names
        assert "session" in names
