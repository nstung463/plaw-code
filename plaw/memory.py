"""Conversation memory — stores the full message history for the agent."""

from __future__ import annotations

from typing import Any


class Memory:
    """A simple list-based conversation history.

    Each entry is an OpenAI-style message dict::

        {"role": "user" | "assistant" | "tool", "content": "..."}

    Tool result entries additionally include ``tool_call_id``.
    """

    def __init__(self, system_prompt: str | None = None) -> None:
        self._messages: list[dict[str, Any]] = []
        if system_prompt:
            self._messages.append({"role": "system", "content": system_prompt})

    # ------------------------------------------------------------------
    # Mutation helpers
    # ------------------------------------------------------------------

    def add_user(self, content: str) -> None:
        """Append a user message."""
        self._messages.append({"role": "user", "content": content})

    def add_assistant(self, content: str) -> None:
        """Append a plain assistant message (no tool calls)."""
        self._messages.append({"role": "assistant", "content": content})

    def add_assistant_tool_calls(self, raw_message: Any) -> None:
        """Append the raw assistant message object that contains tool_calls.

        ``raw_message`` is the :class:`openai.types.chat.ChatCompletionMessage`
        returned by the API.  It is stored as-is so the OpenAI client can
        serialise it correctly on the next round-trip.
        """
        self._messages.append(raw_message)

    def add_tool_result(self, tool_call_id: str, content: str) -> None:
        """Append the result of a tool execution."""
        self._messages.append(
            {
                "role": "tool",
                "tool_call_id": tool_call_id,
                "content": content,
            }
        )

    def clear(self, keep_system: bool = True) -> None:
        """Clear the history, optionally preserving the system prompt."""
        first = self._messages[0] if self._messages else None
        if (
            keep_system
            and isinstance(first, dict)
            and first.get("role") == "system"
        ):
            self._messages = [first]
        else:
            self._messages = []

    # ------------------------------------------------------------------
    # Read-only access
    # ------------------------------------------------------------------

    @property
    def messages(self) -> list[dict[str, Any]]:
        """Return the current message list (not a copy — treat as read-only)."""
        return self._messages

    @property
    def dict_messages(self) -> list[dict[str, Any]]:
        """Return only the dict-typed messages, filtering out raw API objects.

        Raw OpenAI message objects (stored via :meth:`add_assistant_tool_calls`)
        are excluded.  Useful when you need to inspect roles/content without
        type errors.
        """
        return [m for m in self._messages if isinstance(m, dict)]

    def __len__(self) -> int:
        return len(self._messages)

    def __repr__(self) -> str:  # pragma: no cover
        return f"Memory({len(self._messages)} messages)"
