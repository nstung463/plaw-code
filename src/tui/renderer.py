"""Renderer for SimpleTUI - simplified for Textual widgets."""

from __future__ import annotations

from core.events import StreamEvent


class Renderer:
    """Simple renderer for stream events."""

    def render_event(self, event: StreamEvent) -> str | None:
        """Render a stream event to string.

        Returns None if no rendering needed (widget handles it).
        """
        if event.type == "request_start":
            return "Thinking..."

        elif event.type == "message" and event.message:
            return event.message.content

        elif event.type == "tool_call" and event.tool_call:
            args = ", ".join(f"{k}={v!r}" for k, v in event.tool_call.arguments.items())
            return f"{event.tool_call.name}({args})"

        elif event.type == "tool_result" and event.tool_result:
            return f"Result: {event.tool_result.content[:100]}"

        elif event.type == "error":
            return f"Error: {event.error}"

        elif event.type == "request_end":
            if event.stop_reason:
                return f"Done: {event.stop_reason}"

        return None
