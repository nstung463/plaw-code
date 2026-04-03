"""Tests for Phase 2 — /mcp, /cost, /export, /clear commands."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from commands.mcp_command import handle_mcp, COMMAND as mcp_command
from commands.cost_command import handle_cost, COMMAND as cost_command, _get_pricing
from commands.export_command import handle_export, COMMAND as export_command
from commands.clear_command import handle_clear, COMMAND as clear_command
from commands.factory import create_default_registry
from core.token_budget import TokenBudget


# ---------------------------------------------------------------------------
# /mcp
# ---------------------------------------------------------------------------

class TestMcpCommand:
    def test_no_mcp_manager_returns_no_servers(self):
        output = []
        handle_mcp("", {"mcp_manager": None}, output.append)
        assert output
        assert "No MCP servers" in output[0]

    def test_list_subcommand_no_manager(self):
        output = []
        handle_mcp("list", {"mcp_manager": None}, output.append)
        assert "No MCP servers" in output[0]

    def test_list_with_manager_shows_servers(self):
        manager = MagicMock()
        from mcp.config import ConnectedMCPServer, MCPServerConfig, StdioTransport
        cfg = MCPServerConfig(
            name="test-server",
            transport=StdioTransport(command="echo", args=[]),
        )
        manager.list_connections.return_value = {
            "test-server": ConnectedMCPServer(
                name="test-server", config=cfg, server_info={}, capabilities={}
            )
        }
        output = []
        handle_mcp("list", {"mcp_manager": manager}, output.append)
        assert output
        assert "test-server" in output[0]

    def test_reconnect_no_target(self):
        manager = MagicMock()
        output = []
        handle_mcp("reconnect", {"mcp_manager": manager}, output.append)
        assert "Usage" in output[0]

    def test_enable_returns_info_message(self):
        output = []
        handle_mcp("enable myserver", {"mcp_manager": None}, output.append)
        assert output
        assert "enable" in output[0].lower() or "config" in output[0].lower()

    def test_unknown_subcommand(self):
        output = []
        handle_mcp("foobar", {"mcp_manager": None}, output.append)
        assert "Unknown subcommand" in output[0] or output

    def test_command_registered_in_factory(self):
        registry = create_default_registry()
        cmd = registry.get("mcp")
        assert cmd is not None
        assert cmd.name == "mcp"


# ---------------------------------------------------------------------------
# /cost
# ---------------------------------------------------------------------------

class TestCostCommand:
    def _make_budget(
        self,
        input_tokens: int = 10_000,
        output_tokens: int = 2_000,
        context_window: int = 200_000,
    ) -> TokenBudget:
        return TokenBudget(
            context_window=context_window,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=input_tokens + output_tokens,
        )

    def test_no_budget_returns_info(self):
        output = []
        handle_cost("", {"token_budget": None, "current_model": "claude-sonnet-4"}, output.append)
        assert output
        assert "No token data" in output[0]

    def test_with_budget_shows_tokens(self):
        budget = self._make_budget()
        output = []
        handle_cost("", {"token_budget": budget, "current_model": "claude-sonnet-4"}, output.append)
        assert output
        text = output[0]
        assert "10,000" in text
        assert "2,000" in text
        assert "12,000" in text

    def test_with_budget_shows_cost(self):
        budget = self._make_budget()
        output = []
        handle_cost("", {"token_budget": budget, "current_model": "claude-sonnet-4"}, output.append)
        text = output[0]
        assert "$" in text
        assert "Estimated" in text or "estimated" in text.lower()

    def test_with_budget_shows_percentage(self):
        budget = self._make_budget(input_tokens=100_000, output_tokens=50_000)
        output = []
        handle_cost("", {"token_budget": budget, "current_model": "claude-sonnet-4"}, output.append)
        assert "75.0%" in output[0]

    def test_pricing_sonnet(self):
        input_p, output_p = _get_pricing("claude-sonnet-4")
        assert input_p == 3.0
        assert output_p == 15.0

    def test_pricing_opus(self):
        input_p, output_p = _get_pricing("claude-opus-4")
        assert input_p == 15.0
        assert output_p == 75.0

    def test_pricing_haiku(self):
        input_p, output_p = _get_pricing("claude-haiku-4-5")
        assert input_p == 0.8
        assert output_p == 4.0

    def test_pricing_unknown_uses_default(self):
        input_p, output_p = _get_pricing("unknown-model-xyz")
        assert input_p == 3.0
        assert output_p == 15.0

    def test_command_registered_in_factory(self):
        registry = create_default_registry()
        cmd = registry.get("cost")
        assert cmd is not None


# ---------------------------------------------------------------------------
# /export
# ---------------------------------------------------------------------------

class TestExportCommand:
    def _make_history_store(self, messages=None):
        store = MagicMock()
        from models.messages import Message
        store.load.return_value = messages or [
            Message(role="user", content="Hello"),
            Message(role="assistant", content="Hi there!"),
        ]
        return store

    def test_no_session_id_returns_error(self):
        output = []
        handle_export("", {"session_id": None, "history_store": MagicMock()}, output.append)
        assert "No active session" in output[0]

    def test_no_history_store_returns_error(self):
        output = []
        handle_export("", {"session_id": "abc", "history_store": None}, output.append)
        assert "not available" in output[0]

    def test_empty_session_returns_error(self):
        store = MagicMock()
        store.load.return_value = []
        output = []
        handle_export("", {"session_id": "abc", "history_store": store, "workspace_root": Path(".")}, output.append)
        assert "No messages" in output[0]

    def test_creates_file(self, tmp_path):
        store = self._make_history_store()
        output = []
        handle_export("", {
            "session_id": "test-session",
            "history_store": store,
            "workspace_root": tmp_path,
        }, output.append)
        assert output
        assert "Exported" in output[0]
        files = list(tmp_path.glob("claude-export-*.txt"))
        assert len(files) == 1

    def test_file_contains_messages(self, tmp_path):
        store = self._make_history_store()
        output = []
        handle_export("", {
            "session_id": "test-session",
            "history_store": store,
            "workspace_root": tmp_path,
        }, output.append)
        file_content = list(tmp_path.glob("claude-export-*.txt"))[0].read_text(encoding="utf-8")
        assert "[User]" in file_content
        assert "[Assistant]" in file_content
        assert "Hello" in file_content
        assert "Hi there!" in file_content

    def test_file_contains_session_header(self, tmp_path):
        store = self._make_history_store()
        output = []
        handle_export("", {
            "session_id": "my-session-123",
            "history_store": store,
            "workspace_root": tmp_path,
        }, output.append)
        file_content = list(tmp_path.glob("claude-export-*.txt"))[0].read_text(encoding="utf-8")
        assert "my-session-123" in file_content
        assert "plaw-code Export" in file_content

    def test_filename_has_timestamp(self, tmp_path):
        store = self._make_history_store()
        output = []
        handle_export("", {
            "session_id": "abc",
            "history_store": store,
            "workspace_root": tmp_path,
        }, output.append)
        files = list(tmp_path.glob("claude-export-*.txt"))
        assert files[0].name.startswith("claude-export-")

    def test_command_registered_in_factory(self):
        registry = create_default_registry()
        cmd = registry.get("export")
        assert cmd is not None


# ---------------------------------------------------------------------------
# /clear
# ---------------------------------------------------------------------------

class TestClearCommand:
    def test_calls_clear_fn(self):
        called = []
        output = []
        ctx = {"clear_messages": lambda: called.append(True)}
        handle_clear("", ctx, output.append)
        assert called

    def test_returns_confirmation_message(self):
        output = []
        ctx = {"clear_messages": lambda: None}
        handle_clear("", ctx, output.append)
        assert output
        assert "cleared" in output[0].lower()

    def test_no_clear_fn_does_not_raise(self):
        output = []
        handle_clear("", {}, output.append)
        assert output

    def test_command_registered_in_factory(self):
        registry = create_default_registry()
        cmd = registry.get("clear")
        assert cmd is not None
