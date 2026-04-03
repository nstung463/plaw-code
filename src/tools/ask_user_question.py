"""AskUserQuestion tool: prompt the user for input during execution."""

from __future__ import annotations

from typing import Callable

from pydantic import BaseModel, Field

from models.tools import ToolResult
from tools.base import BaseTool


class _AskInput(BaseModel):
    question: str = Field(..., description="The question to ask the user")
    default: str | None = Field(None, description="Default value if user submits empty input")


class AskUserQuestionTool(BaseTool):
    """Ask the user a question and return their typed response.

    Useful for requesting clarification, confirmation before destructive
    actions, or additional parameters not provided initially.
    """

    name = "AskUserQuestion"
    description = (
        "Ask the user a question and wait for their typed response. "
        "Use when you need clarification, a decision, or additional information "
        "that was not provided upfront.\n"
        "Args:\n"
        "  question: The question to ask.\n"
        "  default: Optional default value used when the user submits empty input."
    )
    input_model = _AskInput
    concurrency_safe = False
    mutates_state = False

    def __init__(self, input_callback: Callable[[str], str] | None = None) -> None:
        """
        Args:
            input_callback: Optional function that accepts the prompt string
                and returns the user's response.  Falls back to ``input()``
                when not provided.
        """
        self._input_callback = input_callback or input

    def execute(self, tool_input: BaseModel) -> ToolResult:
        assert isinstance(tool_input, _AskInput)
        prompt = tool_input.question
        if tool_input.default is not None:
            prompt = f"{prompt} [default: {tool_input.default}]"

        try:
            response = self._input_callback(prompt + "\n> ")
        except (EOFError, KeyboardInterrupt):
            response = ""

        if not response.strip() and tool_input.default is not None:
            response = tool_input.default

        return ToolResult(tool_call_id="", name=self.name, content=response)
