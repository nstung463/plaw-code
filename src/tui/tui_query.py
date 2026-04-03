"""Query execution with in-place streaming support."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from typing import Any

from core.app import PlawCodeApp


class QueryExecutor:
    """Handles query execution and streaming, updating widgets in-place."""

    def __init__(self, app: PlawCodeApp) -> None:
        self._app = app

    async def execute(
        self,
        prompt: str,
        current_session: str | None,
        create_assistant: Callable[[str], Awaitable[Any]],   # → AssistantMessage
        mount_thinking: Callable[[str], Awaitable[Any]],     # → ThinkingMessage (future)
        mount_system: Callable[[str], Awaitable[None]],
        mount_error: Callable[[str], Awaitable[None]],
        mount_tool_call: Callable[[str, str], Awaitable[None]],
        mount_tool_result: Callable[[str], Awaitable[None]],
    ) -> str | None:
        """Execute query, stream results in-place, return session_id."""
        session_id, messages, handled = self._app.process_input(
            prompt, session_id=current_session
        )

        if handled:
            for msg in messages:
                if msg.role == "system":
                    await mount_system(msg.content)
            return session_id

        assistant_widget: Any = None
        accumulated: str = ""

        async for event in self._stream_events(messages, session_id):
            etype = event.type

            if etype == "request_start":
                assistant_widget = None
                accumulated = ""

            elif etype == "message" and event.message:
                content = event.message.content
                if not isinstance(content, str):
                    content = str(content)
                accumulated = content
                if assistant_widget is None:
                    assistant_widget = await create_assistant(content)
                else:
                    assistant_widget.stream_chunk(content)
                # Finalise immediately (engine emits full messages, not chunks)
                assistant_widget.finalize(content)

            elif etype == "tool_call" and event.tool_call:
                assistant_widget = None
                accumulated = ""
                args_str = ", ".join(
                    f"{k}={v!r}" for k, v in event.tool_call.arguments.items()
                )
                await mount_tool_call(event.tool_call.name, args_str)

            elif etype == "tool_result" and event.tool_result:
                content = event.tool_result.content
                await mount_tool_result(
                    content if isinstance(content, str) else str(content)
                )

            elif etype == "request_retry":
                await mount_system("↻ Retrying…")

            elif etype == "error":
                await mount_error(event.error or "Unknown error")

            # etype == "request_end" → intentionally silent (no "Done:" clutter)

            # Yield control so Textual can repaint between events.
            await asyncio.sleep(0)

        return session_id

    async def _stream_events(self, messages: list, session_id: str):
        """Async generator wrapping the synchronous engine event loop."""
        existing = self._app.history.load(session_id)
        full_messages = (existing + messages) if existing else messages

        for event in self._app.engine.run(full_messages, thread_id=session_id):
            yield event
            if event.message:
                self._app.history.append(session_id, event.message)
            await asyncio.sleep(0)
