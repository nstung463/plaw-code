"""Tests for Phase 2 — TUI Permission Dialog and TUIApprovalAdapter."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from permissions.adapter import (
    TUIApprovalAdapter,
    ConsoleApprovalAdapter,
    BypassApprovalAdapter,
    NoOpApprovalAdapter,
)
from permissions.models import PermissionAllowDecision, PermissionDenyDecision
from tui.widgets.permission_dialog import PermissionChoice, PermissionDialog


class TestPermissionDialog:
    def test_instantiation(self):
        dlg = PermissionDialog("bash", "Run shell command", {"cmd": "ls"})
        assert dlg._tool_name == "bash"
        assert dlg._description == "Run shell command"
        assert "cmd" in dlg._input_str

    def test_no_args_display(self):
        dlg = PermissionDialog("read", "Read file", {})
        assert dlg._input_str == "(no arguments)"

    def test_long_value_truncated(self):
        long_val = "x" * 100
        dlg = PermissionDialog("write", "Write file", {"content": long_val})
        assert len(dlg._input_str) < 200  # truncated

    def test_choice_map_has_all_button_ids(self):
        """All button IDs used in compose() are present in _CHOICE_MAP."""
        expected_ids = {"allow", "deny", "always-allow", "always-deny"}
        assert expected_ids == set(PermissionDialog._CHOICE_MAP.keys())

    def test_choice_map_completeness(self):
        assert PermissionDialog._CHOICE_MAP["allow"] == PermissionChoice.ALLOW
        assert PermissionDialog._CHOICE_MAP["deny"] == PermissionChoice.DENY
        assert PermissionDialog._CHOICE_MAP["always-allow"] == PermissionChoice.ALWAYS_ALLOW
        assert PermissionDialog._CHOICE_MAP["always-deny"] == PermissionChoice.ALWAYS_DENY


class TestPermissionChoiceEnum:
    def test_all_choices_distinct(self):
        choices = [
            PermissionChoice.ALLOW,
            PermissionChoice.DENY,
            PermissionChoice.ALWAYS_ALLOW,
            PermissionChoice.ALWAYS_DENY,
        ]
        assert len(set(choices)) == 4


class TestTUIApprovalAdapter:
    def _make_tool(self, name: str = "bash"):
        tool = MagicMock()
        tool.name = name
        return tool

    @pytest.mark.asyncio
    async def test_allow_choice_returns_allow_decision(self):
        app = MagicMock()
        app.push_screen_wait = AsyncMock(return_value=PermissionChoice.ALLOW)

        adapter = TUIApprovalAdapter(app)
        result = await adapter.request_approval_async(
            self._make_tool(), {"cmd": "ls"}, "Run ls"
        )
        assert isinstance(result, PermissionAllowDecision)

    @pytest.mark.asyncio
    async def test_always_allow_choice_returns_allow_decision(self):
        app = MagicMock()
        app.push_screen_wait = AsyncMock(return_value=PermissionChoice.ALWAYS_ALLOW)

        adapter = TUIApprovalAdapter(app)
        result = await adapter.request_approval_async(
            self._make_tool(), {}, "desc"
        )
        assert isinstance(result, PermissionAllowDecision)

    @pytest.mark.asyncio
    async def test_deny_choice_returns_deny_decision(self):
        app = MagicMock()
        app.push_screen_wait = AsyncMock(return_value=PermissionChoice.DENY)

        adapter = TUIApprovalAdapter(app)
        result = await adapter.request_approval_async(
            self._make_tool(), {}, "desc"
        )
        assert isinstance(result, PermissionDenyDecision)

    @pytest.mark.asyncio
    async def test_always_deny_choice_returns_deny_decision(self):
        app = MagicMock()
        app.push_screen_wait = AsyncMock(return_value=PermissionChoice.ALWAYS_DENY)

        adapter = TUIApprovalAdapter(app)
        result = await adapter.request_approval_async(
            self._make_tool(), {}, "desc"
        )
        assert isinstance(result, PermissionDenyDecision)

    @pytest.mark.asyncio
    async def test_push_screen_wait_called_with_dialog(self):
        app = MagicMock()
        app.push_screen_wait = AsyncMock(return_value=PermissionChoice.ALLOW)

        adapter = TUIApprovalAdapter(app)
        await adapter.request_approval_async(self._make_tool("mytool"), {"x": 1}, "My desc")

        app.push_screen_wait.assert_called_once()
        dialog_arg = app.push_screen_wait.call_args[0][0]
        assert isinstance(dialog_arg, PermissionDialog)
        assert dialog_arg._tool_name == "mytool"
        assert dialog_arg._description == "My desc"


class TestExistingAdaptersUnchanged:
    """Verify other adapters are not broken."""

    def test_bypass_always_allows(self):
        tool = MagicMock()
        tool.name = "bash"
        adapter = BypassApprovalAdapter()
        result = adapter.request_approval(tool, {}, "desc")
        assert isinstance(result, PermissionAllowDecision)

    def test_noop_always_denies(self):
        tool = MagicMock()
        tool.name = "bash"
        adapter = NoOpApprovalAdapter()
        result = adapter.request_approval(tool, {}, "desc")
        assert isinstance(result, PermissionDenyDecision)
