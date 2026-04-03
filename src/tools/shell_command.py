from __future__ import annotations

import subprocess
from pathlib import Path

from pydantic import BaseModel, Field

from models.tools import ToolResult
from tools.base import BaseTool
from tools.runtime_utils import truncate_output


class ShellCommandInput(BaseModel):
    command: str = Field(description="Command to run in the workspace root shell.")
    timeout_seconds: int = Field(default=30, ge=1, le=300)


class ShellCommandTool(BaseTool):
    name = "shell_command"
    description = "Run a shell command in the workspace root and capture stdout/stderr."
    input_model = ShellCommandInput
    mutates_state = True

    def __init__(self, workspace_root: Path) -> None:
        self.workspace_root = workspace_root

    def execute(self, tool_input: BaseModel) -> ToolResult:
        assert isinstance(tool_input, ShellCommandInput)
        try:
            completed = subprocess.run(
                [
                    "powershell",
                    "-NoProfile",
                    "-Command",
                    tool_input.command,
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                cwd=self.workspace_root,
                timeout=tool_input.timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return ToolResult(
                tool_call_id="",
                name=self.name,
                content=f"Command timed out after {tool_input.timeout_seconds} seconds",
                is_error=True,
                metadata={"timeout_seconds": tool_input.timeout_seconds},
            )

        stdout = completed.stdout.strip()
        stderr = completed.stderr.strip()
        sections: list[str] = []
        if stdout:
            sections.append(f"STDOUT:\n{stdout}")
        if stderr:
            sections.append(f"STDERR:\n{stderr}")
        if not sections:
            sections.append("Command produced no output.")
        content = "\n\n".join(sections)
        truncated, was_truncated = truncate_output(content)
        return ToolResult(
            tool_call_id="",
            name=self.name,
            content=truncated,
            is_error=completed.returncode != 0,
            metadata={
                "command": tool_input.command,
                "returncode": completed.returncode,
                "cwd": str(self.workspace_root),
                "truncated": was_truncated,
            },
        )
