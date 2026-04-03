from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, Field

from models.tools import ToolResult
from tools.base import BaseTool
from tools.runtime_utils import truncate_output


class GlobSearchInput(BaseModel):
    pattern: str = Field(description="Glob pattern relative to the workspace root.")
    limit: int = Field(default=200, ge=1, le=1_000)


class GlobSearchTool(BaseTool):
    name = "glob_search"
    description = "List workspace files matching a glob pattern."
    input_model = GlobSearchInput
    concurrency_safe = True

    def __init__(self, workspace_root: Path) -> None:
        self.workspace_root = workspace_root

    def execute(self, tool_input: BaseModel) -> ToolResult:
        assert isinstance(tool_input, GlobSearchInput)
        matches = [
            str(path.relative_to(self.workspace_root))
            for path in self.workspace_root.glob(tool_input.pattern)
            if path.is_file()
        ]
        matches.sort()
        limited = matches[: tool_input.limit]
        content = "\n".join(limited)
        truncated, was_truncated = truncate_output(content)
        return ToolResult(
            tool_call_id="",
            name=self.name,
            content=truncated,
            metadata={
                "pattern": tool_input.pattern,
                "count": len(matches),
                "returned": len(limited),
                "truncated": was_truncated or len(matches) > len(limited),
            },
        )
