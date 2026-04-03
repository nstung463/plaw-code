"""Shell command tool — run arbitrary shell commands and capture output."""

from __future__ import annotations

import subprocess
from typing import Any

from plaw.tools.base import Tool

# Safety cap on output returned to the model
_MAX_OUTPUT_CHARS = 8_000


class ShellTool(Tool):
    """Execute a shell command and return its combined stdout + stderr."""

    name = "run_shell"
    description = (
        "Run a shell command and return the combined stdout and stderr output. "
        "Use for tasks like installing packages, running tests, or inspecting "
        "the filesystem.  Commands are executed with a 60-second timeout."
    )
    parameters: dict[str, Any] = {
        "type": "object",
        "properties": {
            "command": {
                "type": "string",
                "description": "The shell command to execute.",
            },
            "workdir": {
                "type": "string",
                "description": (
                    "Optional working directory for the command. "
                    "Defaults to the current working directory."
                ),
            },
        },
        "required": ["command"],
    }

    def run(self, command: str, workdir: str | None = None) -> str:  # type: ignore[override]
        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=60,
                cwd=workdir or None,
            )
            output = result.stdout + result.stderr
            if len(output) > _MAX_OUTPUT_CHARS:
                output = output[:_MAX_OUTPUT_CHARS] + "\n… (output truncated)"
            if not output.strip():
                output = "(no output)"
            exit_code_line = f"\n[exit code: {result.returncode}]"
            return output + exit_code_line
        except subprocess.TimeoutExpired:
            return "Error: command timed out after 60 seconds."
        except Exception as exc:  # noqa: BLE001
            return f"Error running command: {exc}"
