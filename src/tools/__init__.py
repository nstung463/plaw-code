"""Tool framework."""

from __future__ import annotations

import os
from pathlib import Path

from tools.file_edit import FileEditTool
from tools.file_read import FileReadTool
from tools.file_write import FileWriteTool
from tools.glob_search import GlobSearchTool
from tools.grep_search import GrepSearchTool
from tools.notebook_edit import NotebookEditTool
from tools.registry import ToolRegistry
from tools.shell_command import ShellCommandTool
from tools.web_fetch import WebFetchTool
from tools.web_search import WebSearchTool


def create_default_tool_registry(workspace_root: Path) -> ToolRegistry:
    tools = [
        FileReadTool(workspace_root),
        FileWriteTool(workspace_root),
        FileEditTool(workspace_root),
        GlobSearchTool(workspace_root),
        GrepSearchTool(workspace_root),
        ShellCommandTool(workspace_root),
        NotebookEditTool(),
        WebFetchTool(),
    ]

    # Add WebSearch if API key is available
    tavily_api_key = os.getenv("TAVILY_API_KEY")
    if tavily_api_key:
        try:
            tools.append(WebSearchTool(api_key=tavily_api_key))
        except ImportError:
            pass  # Tavily not installed, skip

    return ToolRegistry(tools)
