"""Tools sub-package — all built-in tools are exported here."""

from plaw.tools.base import Tool
from plaw.tools.file_edit import ReadFileTool, WriteFileTool, EditFileTool
from plaw.tools.shell import ShellTool

__all__ = [
    "Tool",
    "ReadFileTool",
    "WriteFileTool",
    "EditFileTool",
    "ShellTool",
]


def default_tools() -> list[Tool]:
    """Return the standard set of built-in tools."""
    return [ReadFileTool(), WriteFileTool(), EditFileTool(), ShellTool()]
