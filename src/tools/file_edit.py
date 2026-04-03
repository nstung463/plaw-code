from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, Field

from models.tools import ToolResult
from tools.base import BaseTool
from tools.runtime_utils import resolve_workspace_path


class FileEditInput(BaseModel):
    path: str = Field(description="Path to a text file inside the workspace.")
    old_text: str = Field(description="Exact text to replace.")
    new_text: str = Field(description="Replacement text.")


class FileEditTool(BaseTool):
    name = "file_edit"
    description = "Replace exactly one matching text block in a UTF-8 file."
    input_model = FileEditInput
    mutates_state = True

    def __init__(self, workspace_root: Path) -> None:
        self.workspace_root = workspace_root

    def execute(self, tool_input: BaseModel) -> ToolResult:
        assert isinstance(tool_input, FileEditInput)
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
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            return ToolResult(
                tool_call_id="",
                name=self.name,
                content=f"Unsupported non-text file: {tool_input.path}",
                is_error=True,
            )
        occurrences = content.count(tool_input.old_text)
        if occurrences == 0:
            return ToolResult(
                tool_call_id="",
                name=self.name,
                content=f"No match found in {tool_input.path}",
                is_error=True,
            )
        if occurrences > 1:
            return ToolResult(
                tool_call_id="",
                name=self.name,
                content=f"Edit is ambiguous: found {occurrences} matches in {tool_input.path}",
                is_error=True,
            )
        updated = content.replace(tool_input.old_text, tool_input.new_text, 1)
        path.write_text(updated, encoding="utf-8")
        return ToolResult(
            tool_call_id="",
            name=self.name,
            content=f"Edited {tool_input.path}",
            metadata={"path": str(path), "replacements": 1},
        )
