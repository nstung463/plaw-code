from __future__ import annotations

import subprocess
from pathlib import Path

from pydantic import BaseModel, Field

from models.tools import ToolResult
from tools.base import BaseTool
from tools.runtime_utils import truncate_output


class GrepSearchInput(BaseModel):
    pattern: str = Field(description="Regex or literal pattern to search for.")
    glob: str = Field(default="**/*", description="Glob filter for files inside the workspace.")
    limit: int = Field(default=200, ge=1, le=1_000)


class GrepSearchTool(BaseTool):
    name = "grep_search"
    description = "Search workspace file contents, preferring ripgrep when available."
    input_model = GrepSearchInput
    concurrency_safe = True

    def __init__(self, workspace_root: Path) -> None:
        self.workspace_root = workspace_root

    def execute(self, tool_input: BaseModel) -> ToolResult:
        assert isinstance(tool_input, GrepSearchInput)
        rg_result = self._run_ripgrep(tool_input)
        if rg_result is not None:
            return rg_result
        return self._run_python_search(tool_input)

    def _run_ripgrep(self, tool_input: GrepSearchInput) -> ToolResult | None:
        try:
            completed = subprocess.run(
                [
                    "rg",
                    "--line-number",
                    "--no-heading",
                    "--glob",
                    tool_input.glob,
                    tool_input.pattern,
                    str(self.workspace_root),
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                cwd=self.workspace_root,
                timeout=30,
                check=False,
            )
        except FileNotFoundError:
            return None

        if completed.returncode not in (0, 1):
            return ToolResult(
                tool_call_id="",
                name=self.name,
                content=completed.stderr.strip() or "ripgrep failed",
                is_error=True,
                metadata={"returncode": completed.returncode},
            )

        lines = [line for line in completed.stdout.splitlines() if line.strip()]
        limited = lines[: tool_input.limit]
        content = "\n".join(limited)
        truncated, was_truncated = truncate_output(content)
        return ToolResult(
            tool_call_id="",
            name=self.name,
            content=truncated,
            metadata={
                "pattern": tool_input.pattern,
                "glob": tool_input.glob,
                "count": len(lines),
                "returned": len(limited),
                "truncated": was_truncated or len(lines) > len(limited),
                "engine": "rg",
            },
        )

    def _run_python_search(self, tool_input: GrepSearchInput) -> ToolResult:
        matches: list[str] = []
        for path in self.workspace_root.glob(tool_input.glob):
            if not path.is_file():
                continue
            try:
                lines = path.read_text(encoding="utf-8").splitlines()
            except UnicodeDecodeError:
                continue
            for line_number, line in enumerate(lines, start=1):
                if tool_input.pattern in line:
                    rel_path = path.relative_to(self.workspace_root)
                    matches.append(f"{rel_path}:{line_number}:{line}")
                    if len(matches) >= tool_input.limit:
                        break
            if len(matches) >= tool_input.limit:
                break
        content = "\n".join(matches)
        truncated, was_truncated = truncate_output(content)
        return ToolResult(
            tool_call_id="",
            name=self.name,
            content=truncated,
            metadata={
                "pattern": tool_input.pattern,
                "glob": tool_input.glob,
                "count": len(matches),
                "returned": len(matches),
                "truncated": was_truncated,
                "engine": "python",
            },
        )
