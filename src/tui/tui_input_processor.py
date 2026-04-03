"""Input processing logic for the TUI."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from tui.slash_registry import is_exit_command, resolve_line


class InputProcessor:
    """Processes user input (commands and messages)."""

    def __init__(
        self,
        cmd_handler: Any,
        query_executor: Any,
        current_session_fn: Callable[[], str | None] | None = None,
        clear_messages_fn: Callable[[], None] | None = None,
    ) -> None:
        self._cmd_handler = cmd_handler
        self._query_executor = query_executor
        self._get_session = current_session_fn or (lambda: None)
        self._clear_messages = clear_messages_fn or (lambda: None)

    async def process(
        self,
        user_input: str,
        current_session: str | None,
        mount_user: Callable[..., Awaitable[None]],
        create_assistant: Callable[[str], Awaitable[Any]],
        create_thinking: Callable[[str], Awaitable[Any]],
        mount_system: Callable[[str], Awaitable[None]],
        mount_error: Callable[[str], Awaitable[None]],
        mount_tool_call: Callable[[str, str], Awaitable[None]],
        mount_tool_result: Callable[[str], Awaitable[None]],
    ) -> str | None:
        """Process user input. Returns new session_id or None."""
        if is_exit_command(user_input):
            await mount_system("Goodbye!")
            return None

        if user_input.startswith("/"):
            return await self._handle_command(
                user_input,
                current_session,
                mount_system,
                mount_error,
            )

        return await self._query_executor.execute(
            user_input,
            current_session,
            create_assistant,
            create_thinking,
            mount_system,
            mount_error,
            mount_tool_call,
            mount_tool_result,
        )

    async def _handle_command(
        self,
        command: str,
        current_session: str | None,
        mount_system: Callable[[str], Awaitable[None]],
        mount_error: Callable[[str], Awaitable[None]],
    ) -> str | None:
        """Dispatch slash commands (canonical names from slash_registry)."""
        canon = resolve_line(command)
        if canon is None:
            await mount_error(f"Unknown command: {command}")
            return None

        if canon == "/help":
            self._cmd_handler.handle_help(mount_system)
            return None

        if canon == "/sessions":
            self._cmd_handler.handle_sessions(mount_system)
            return None

        if canon == "/resume":
            return await self._cmd_handler.handle_resume(
                command, mount_system, mount_error
            )

        if canon == "/model":
            self._cmd_handler.handle_model(command, mount_system)
            return None

        if canon == "/doctor":
            self._cmd_handler.handle_doctor(mount_system)
            return None

        if canon == "/mcp":
            self._cmd_handler.handle_mcp(command, mount_system, mount_error)
            return None

        if canon == "/cost":
            self._cmd_handler.handle_cost(current_session, mount_system)
            return None

        if canon == "/context":
            self._cmd_handler.handle_context(mount_system)
            return None

        if canon == "/summary":
            self._cmd_handler.handle_summary(current_session, mount_system, mount_error)
            return None

        if canon == "/session":
            self._cmd_handler.handle_session(command, current_session, mount_system, mount_error)
            return None

        if canon == "/export":
            self._cmd_handler.handle_export(current_session, mount_system, mount_error)
            return None

        if canon == "/clear":
            self._cmd_handler.handle_clear(self._clear_messages, mount_system)
            return None

        await mount_error(f"Unknown command: {command}")
        return None
