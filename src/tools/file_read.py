from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, Field

from models.tools import ToolResult
from tools.base import BaseTool
from tools.runtime_utils import resolve_workspace_path, truncate_output


class FileReadInput(BaseModel):
    path: str = Field(description="Path to a text file inside the workspace.")


class FileReadTool(BaseTool):
    name = "file_read"
    description = "Read a UTF-8 text file from the workspace."
    input_model = FileReadInput
    concurrency_safe = True

    def __init__(self, workspace_root: Path) -> None:
        self.workspace_root = workspace_root

    def execute(self, tool_input: BaseModel) -> ToolResult:
        assert isinstance(tool_input, FileReadInput)
        try:
            path = resolve_workspace_path(self.workspace_root, tool_input.path)
        except ValueError as exc:
            return ToolResult(
                tool_call_id="",
                name=self.name,
                content=str(exc),
                is_error=True,
            )
        if not path.exists():
            return ToolResult(
                tool_call_id="",
                name=self.name,
                content=f"File not found: {tool_input.path}",
                is_error=True,
            )
        if path.is_dir():
            return ToolResult(
                tool_call_id="",
                name=self.name,
                content=f"Expected file but found directory: {tool_input.path}",
                is_error=True,
            )
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            return ToolResult(
                tool_call_id="",
                name=self.name,
                content=f"Unsupported non-text file: {tool_input.path}",
                is_error=True,
            )
        truncated, was_truncated = truncate_output(content)
        return ToolResult(
            tool_call_id="",
            name=self.name,
            content=truncated,
            metadata={"path": str(path), "truncated": was_truncated},
        )
