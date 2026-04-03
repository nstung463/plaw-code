"""Core agent loop.

The :class:`Agent` class ties together the model client, tool registry, and
conversation memory into a simple agentic loop::

    user input → model response → (optional) tool calls → tool results
                       ↑_________________________|

The loop continues calling the model until it returns a plain text response
(no more tool calls), at which point :meth:`Agent.chat` returns that response.
"""

from __future__ import annotations

import json
import logging
from typing import Any, Callable

from plaw.memory import Memory
from plaw.tools.base import Tool

logger = logging.getLogger(__name__)


class Agent:
    """An AI agent that can use tools to accomplish tasks.

    Parameters
    ----------
    client:
        An OpenAI-compatible client (e.g. ``openai.OpenAI()``).
    model:
        The model name to use (e.g. ``"gpt-4o"``).
    tools:
        List of :class:`~plaw.tools.base.Tool` instances the agent may call.
    system_prompt:
        Optional system prompt prepended to every conversation.
    max_tool_rounds:
        Maximum number of consecutive tool-call rounds before the agent stops
        and asks the user for clarification.  Prevents infinite loops.
    on_tool_call:
        Optional callback invoked *before* each tool executes.  Receives the
        tool name and its parsed arguments dict.
    on_tool_result:
        Optional callback invoked *after* each tool executes.  Receives the
        tool name and the result string.
    """

    DEFAULT_SYSTEM_PROMPT = (
        "You are plaw-code, a helpful AI coding assistant. "
        "You can read and edit files, run shell commands, and help with any "
        "programming task. Always think step by step, use tools when needed, "
        "and explain what you are doing."
    )

    def __init__(
        self,
        client: Any,
        model: str = "gpt-4o",
        tools: list[Tool] | None = None,
        system_prompt: str | None = None,
        max_tool_rounds: int = 20,
        on_tool_call: Callable[[str, dict[str, Any]], None] | None = None,
        on_tool_result: Callable[[str, str], None] | None = None,
    ) -> None:
        self._client = client
        self._model = model
        self._tools: dict[str, Tool] = {}
        self._memory = Memory(system_prompt or self.DEFAULT_SYSTEM_PROMPT)
        self._max_tool_rounds = max_tool_rounds
        self._on_tool_call = on_tool_call
        self._on_tool_result = on_tool_result

        for tool in tools or []:
            self.register_tool(tool)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def register_tool(self, tool: Tool) -> None:
        """Register a tool so the agent can call it."""
        if not tool.name:
            raise ValueError(f"Tool {type(tool).__name__} has no name.")
        self._tools[tool.name] = tool

    @property
    def memory(self) -> Memory:
        """The agent's conversation memory."""
        return self._memory

    @property
    def tools(self) -> dict[str, Tool]:
        """Registry of available tools, keyed by name."""
        return dict(self._tools)

    def chat(self, user_message: str) -> str:
        """Send *user_message*, run the agentic loop, and return the final reply.

        This is the main entry point for interacting with the agent.

        Parameters
        ----------
        user_message:
            The user's input text.

        Returns
        -------
        str
            The model's final plain-text response after any tool calls are
            resolved.
        """
        self._memory.add_user(user_message)

        tool_schemas = [t.to_openai_schema() for t in self._tools.values()]

        for _round in range(self._max_tool_rounds + 1):
            response_msg = self._call_model(tool_schemas)

            # --- No tool calls: we have the final answer --------------------
            if not getattr(response_msg, "tool_calls", None):
                content = response_msg.content or ""
                self._memory.add_assistant(content)
                return content

            # --- One or more tool calls -------------------------------------
            # Store the raw assistant message (needed for the OpenAI API)
            self._memory.add_assistant_tool_calls(response_msg)

            for tool_call in response_msg.tool_calls:
                result = self._execute_tool_call(tool_call)
                self._memory.add_tool_result(tool_call.id, result)

            if _round >= self._max_tool_rounds:
                # Safety valve: abort after too many rounds
                abort_msg = (
                    "I reached the maximum number of tool-call rounds. "
                    "Please clarify what you'd like me to do next."
                )
                self._memory.add_assistant(abort_msg)
                return abort_msg

        # Should be unreachable
        return ""  # pragma: no cover

    def reset(self) -> None:
        """Clear conversation history (keeps the system prompt)."""
        self._memory.clear(keep_system=True)

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _call_model(self, tool_schemas: list[dict[str, Any]]) -> Any:
        """Call the model API and return the response message object."""
        kwargs: dict[str, Any] = {
            "model": self._model,
            "messages": self._memory.messages,
        }
        if tool_schemas:
            kwargs["tools"] = tool_schemas

        logger.debug("Calling model %s with %d messages", self._model, len(self._memory))
        response = self._client.chat.completions.create(**kwargs)
        return response.choices[0].message

    def _execute_tool_call(self, tool_call: Any) -> str:
        """Parse and execute a single tool call; return the result string."""
        name = tool_call.function.name
        try:
            args: dict[str, Any] = json.loads(tool_call.function.arguments or "{}")
        except json.JSONDecodeError as exc:
            return f"Error: could not parse tool arguments: {exc}"

        logger.debug("Tool call: %s(%s)", name, args)

        if self._on_tool_call:
            self._on_tool_call(name, args)

        tool = self._tools.get(name)
        if tool is None:
            result = f"Error: unknown tool '{name}'."
        else:
            try:
                result = tool.run(**args)
            except Exception as exc:  # noqa: BLE001
                result = f"Error executing tool '{name}': {exc}"

        logger.debug("Tool result (%s): %s", name, result[:200])

        if self._on_tool_result:
            self._on_tool_result(name, result)

        return result
