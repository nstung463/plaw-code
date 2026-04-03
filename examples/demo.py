#!/usr/bin/env python3
"""Simple demo that shows how to use plaw-code programmatically.

This demo uses a *mock* client so you can run it without an API key.
It wires together the core components to show the agent loop in action.

Run with:
    python examples/demo.py
"""

from __future__ import annotations

import json
import sys
import os

# Allow running from the repo root without installing the package
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from plaw.agent import Agent
from plaw.memory import Memory
from plaw.tools import ReadFileTool, WriteFileTool, ShellTool


# ---------------------------------------------------------------------------
# A minimal mock client that simulates a model responding to tool calls
# ---------------------------------------------------------------------------

class _FunctionCall:
    def __init__(self, name: str, arguments: str) -> None:
        self.name = name
        self.arguments = arguments


class _ToolCall:
    def __init__(self, id: str, name: str, arguments: str) -> None:
        self.id = id
        self.function = _FunctionCall(name, arguments)


class _Message:
    def __init__(self, content=None, tool_calls=None):
        self.content = content
        self.tool_calls = tool_calls


class _Choice:
    def __init__(self, message):
        self.message = message


class _Response:
    def __init__(self, message):
        self.choices = [_Choice(message)]


class MockOpenAIClient:
    """A scripted mock that drives a pre-planned tool-call sequence."""

    def __init__(self) -> None:
        self._call_count = 0
        # Sequence of responses to return on each model call
        self._responses = [
            # Round 1: model decides to write a file
            _Message(
                content=None,
                tool_calls=[
                    _ToolCall(
                        id="call_1",
                        name="write_file",
                        arguments=json.dumps({
                            "path": "/tmp/plaw_demo_hello.py",
                            "content": 'print("Hello from plaw-code!")\n',
                        }),
                    )
                ],
            ),
            # Round 2: model decides to run the file
            _Message(
                content=None,
                tool_calls=[
                    _ToolCall(
                        id="call_2",
                        name="run_shell",
                        arguments=json.dumps({"command": "python /tmp/plaw_demo_hello.py"}),
                    )
                ],
            ),
            # Round 3: model gives a final answer
            _Message(
                content=(
                    "I created `/tmp/plaw_demo_hello.py` and ran it. "
                    "The output was: Hello from plaw-code!"
                ),
                tool_calls=None,
            ),
        ]

    @property
    def chat(self):
        return self

    @property
    def completions(self):
        return self

    def create(self, **kwargs) -> _Response:
        response = self._responses[self._call_count]
        self._call_count += 1
        return _Response(response)


# ---------------------------------------------------------------------------
# Demo runner
# ---------------------------------------------------------------------------

def _banner(text: str) -> None:
    width = 60
    print("=" * width)
    print(f"  {text}")
    print("=" * width)


def main() -> None:
    _banner("plaw-code Demo")
    print()
    print("This demo wires up a mock model client to show the agent loop.")
    print("No API key required.\n")

    # Set up the agent with file + shell tools
    agent = Agent(
        client=MockOpenAIClient(),
        model="mock-model",
        tools=[WriteFileTool(), ReadFileTool(), ShellTool()],
        on_tool_call=lambda name, args: print(f"  [tool call]   {name}({json.dumps(args)})"),
        on_tool_result=lambda name, result: print(f"  [tool result] {name}: {result[:200]}"),
    )

    user_message = "Write a Python hello-world script and run it."
    print(f"User: {user_message}\n")

    reply = agent.chat(user_message)

    print(f"\nAgent: {reply}\n")
    _banner("Demo complete")
    print()
    print("Next steps:")
    print("  • Set OPENAI_API_KEY and run: plaw")
    print("  • Browse plaw/ to see how the agent loop works")
    print("  • Add your own tools by subclassing plaw.tools.base.Tool")


if __name__ == "__main__":
    main()
