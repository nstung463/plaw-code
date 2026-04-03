from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, Field

from models.tools import ToolResult
from tools.base import BaseTool
from tools.runtime_utils import resolve_workspace_path


class FileWriteInput(BaseModel):
    path: str = Field(description="Path to a text file inside the workspace.")
    content: str = Field(description="Full file contents to write.")


class FileWriteTool(BaseTool):
    name = "file_write"
    description = "Create or overwrite a UTF-8 text file inside the workspace."
    input_model = FileWriteInput
    mutates_state = True

    def __init__(self, workspace_root: Path) -> None:
        self.workspace_root = workspace_root

    def execute(self, tool_input: BaseModel) -> ToolResult:
        assert isinstance(tool_input, FileWriteInput)
        try:
            path = resolve_workspace_path(self.workspace_root, tool_input.path)
        except ValueError as exc:
            return ToolResult(
                tool_call_id="",
                name=self.name,
                content=str(exc),
                is_error=True,
            )
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(tool_input.content, encoding="utf-8")
        return ToolResult(
            tool_call_id="",
            name=self.name,
            content=f"Wrote {len(tool_input.content)} characters to {tool_input.path}",
            metadata={"path": str(path), "bytes_written": len(tool_input.content.encode('utf-8'))},
        )
