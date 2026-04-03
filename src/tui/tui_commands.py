"""Command handlers for the TUI."""

from __future__ import annotations

import platform
import sys
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

from core.app import PlawCodeApp
from tui.slash_registry import format_help_commands_block


class CommandHandler:
    """Handles slash commands for TUI."""

    def __init__(
        self,
        app_instance: PlawCodeApp,
        workspace_root: Path,
        data_dir: Path,
    ) -> None:
        self._app = app_instance
        self._workspace_root = workspace_root
        self._data_dir = data_dir

    # ── /help ────────────────────────────────────────────────────────────

    def handle_help(self, mount_system: Callable[[str], Any]) -> None:
        help_text = f"""
{format_help_commands_block()}

Keys:
  Up / Down      History navigation
  Tab            Cycle slash completions
  Right          Accept ghost suggestion
  F1             Show this help
  Ctrl+L / K     Clear screen
  Ctrl+T         Expand/collapse last thinking block
  Ctrl+C         Cancel / exit
"""
        mount_system(help_text.strip())

    # ── /sessions ────────────────────────────────────────────────────────

    def handle_sessions(self, mount_system: Callable[[str], Any]) -> None:
        from tui.history import SessionManager
        mgr = SessionManager(self._app.history)
        mount_system(mgr.format_session_list(mgr.list_sessions()))

    # ── /resume ──────────────────────────────────────────────────────────

    async def handle_resume(
        self,
        command: str,
        mount_system: Callable[[str], Any],
        mount_error: Callable[[str], Any],
    ) -> str | None:
        parts = command.split(maxsplit=1)
        if len(parts) < 2 or not parts[1].strip():
            await mount_error("Usage: /resume <session_id>")
            return None

        session_id = parts[1].strip()
        from tui.history import SessionManager
        mgr = SessionManager(self._app.history)
        found = mgr.find_session(session_id)
        if not found:
            await mount_error(f"Session not found: {session_id}")
            return None
        success, msg = mgr.resume_session(found)
        if success:
            await mount_system(msg)
            return found
        await mount_error(msg)
        return None

    # ── /model ───────────────────────────────────────────────────────────

    def handle_model(self, command: str, mount_system: Callable[[str], Any]) -> None:
        parts = command.split(maxsplit=1)
        if len(parts) > 1:
            new_model = parts[1].strip()
            self._app.engine.model_name = new_model
            mount_system(f"Model set to: {new_model}")
        else:
            mount_system(f"Current model: {self._app.engine.model_name}")

    # ── /doctor ──────────────────────────────────────────────────────────

    def handle_doctor(self, mount_system: Callable[[str], Any]) -> None:
        budget = self._app.get_current_budget()
        token_info = (
            f"  Tokens used:  {budget.total_tokens:,} / {budget.context_window:,} "
            f"({budget.usage_ratio * 100:.1f}%)"
            if budget
            else "  No token data yet."
        )
        mount_system(
            f"System Info:\n"
            f"  Python:    {sys.version.split()[0]}\n"
            f"  Platform:  {platform.platform()}\n"
            f"  Model:     {self._app.engine.model_name}\n"
            f"  Workspace: {self._workspace_root}\n"
            f"  Data dir:  {self._data_dir}\n"
            f"{token_info}"
        )

    # ── /mcp ─────────────────────────────────────────────────────────────

    def handle_mcp(
        self,
        command: str,
        mount_system: Callable[[str], Any],
        mount_error: Callable[[str], Any],
    ) -> None:
        from commands.mcp_command import handle_mcp
        args = command.split(maxsplit=1)[1] if len(command.split(maxsplit=1)) > 1 else ""
        output: list[str] = []
        ctx: dict[str, Any] = {"mcp_manager": getattr(self._app, "mcp_manager", None)}
        handle_mcp(args, ctx, lambda msg: output.append(msg or ""))
        mount_system("\n".join(output) if output else "No MCP servers configured.")

    # ── /cost ────────────────────────────────────────────────────────────

    def handle_cost(self, session_id: str | None, mount_system: Callable[[str], Any]) -> None:
        from commands.cost_command import handle_cost
        budget = self._app.get_current_budget()
        ctx: dict[str, Any] = {
            "token_budget": budget,
            "current_model": self._app.current_model,
        }
        output: list[str] = []
        handle_cost("", ctx, lambda msg: output.append(msg or ""))
        mount_system("\n".join(output))

    # ── /context ─────────────────────────────────────────────────────────

    def handle_context(self, mount_system: Callable[[str], Any]) -> None:
        from commands.context_command import handle_context
        budget = self._app.get_current_budget()
        ctx: dict[str, Any] = {"token_budget": budget}
        output: list[str] = []
        handle_context("", ctx, lambda msg: output.append(msg or ""))
        mount_system("\n".join(output))

    # ── /summary ─────────────────────────────────────────────────────────

    def handle_summary(
        self,
        session_id: str | None,
        mount_system: Callable[[str], Any],
        mount_error: Callable[[str], Any],
    ) -> None:
        from commands.summary_command import handle_summary
        ctx: dict[str, Any] = {
            "history_store": self._app.history,
            "session_id": session_id,
            "provider": self._app.provider,
        }
        output: list[str] = []
        handle_summary("", ctx, lambda msg: output.append(msg or ""))
        result = "\n".join(output)
        if "No active session" in result or "No conversation" in result:
            mount_error(result)
        else:
            mount_system(result)

    # ── /session ─────────────────────────────────────────────────────────

    def handle_session(
        self,
        command: str,
        session_id: str | None,
        mount_system: Callable[[str], Any],
        mount_error: Callable[[str], Any],
    ) -> None:
        from commands.session_command import handle_session
        args = command.split(maxsplit=1)[1].strip() if len(command.split(maxsplit=1)) > 1 else ""
        ctx: dict[str, Any] = {
            "metadata_store": self._app.metadata_store,
            "session_id": session_id,
        }
        output: list[str] = []
        handle_session(args, ctx, lambda msg: output.append(msg or ""))
        result = "\n".join(output)
        if "Unknown subcommand" in result or "No active session" in result:
            mount_error(result)
        else:
            mount_system(result)

    # ── /export ──────────────────────────────────────────────────────────

    def handle_export(
        self,
        session_id: str | None,
        mount_system: Callable[[str], Any],
        mount_error: Callable[[str], Any],
    ) -> None:
        from commands.export_command import handle_export
        ctx: dict[str, Any] = {
            "session_id": session_id,
            "history_store": self._app.history,
            "workspace_root": self._workspace_root,
        }
        output: list[str] = []
        handle_export("", ctx, lambda msg: output.append(msg or ""))
        result = "\n".join(output)
        if any(x in result for x in ("No active session", "not available", "No messages")):
            mount_error(result)
        else:
            mount_system(result)

    # ── /clear ───────────────────────────────────────────────────────────

    def handle_clear(
        self,
        clear_messages_fn: Callable[[], None],
        mount_system: Callable[[str], Any],
    ) -> None:
        clear_messages_fn()
        mount_system("Conversation cleared.")
