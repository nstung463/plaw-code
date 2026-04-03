"""File-editing tools: read, write, and patch files on disk."""

from __future__ import annotations

import os
from typing import Any

from plaw.tools.base import Tool


class ReadFileTool(Tool):
    """Read the contents of a file."""

    name = "read_file"
    description = (
        "Read the full text content of a file at the given path. "
        "Use this before editing to understand the current content."
    )
    parameters: dict[str, Any] = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "Absolute or relative path to the file to read.",
            },
        },
        "required": ["path"],
    }

    def run(self, path: str) -> str:  # type: ignore[override]
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as fh:
                content = fh.read()
            return content if content else "(empty file)"
        except FileNotFoundError:
            return f"Error: file not found: {path}"
        except OSError as exc:
            return f"Error reading {path}: {exc}"


class WriteFileTool(Tool):
    """Create or overwrite a file with the supplied content."""

    name = "write_file"
    description = (
        "Write text content to a file, creating it (and any missing parent "
        "directories) if it does not exist, or overwriting it if it does."
    )
    parameters: dict[str, Any] = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "Absolute or relative path to the file to write.",
            },
            "content": {
                "type": "string",
                "description": "The text content to write to the file.",
            },
        },
        "required": ["path", "content"],
    }

    def run(self, path: str, content: str) -> str:  # type: ignore[override]
        try:
            os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(content)
            return f"Successfully wrote {len(content)} characters to {path}."
        except OSError as exc:
            return f"Error writing {path}: {exc}"


class EditFileTool(Tool):
    """Apply a targeted find-and-replace to a file."""

    name = "edit_file"
    description = (
        "Replace the first occurrence of `old_str` with `new_str` in the "
        "specified file.  Use read_file first to confirm the exact text to replace."
    )
    parameters: dict[str, Any] = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "Path to the file to edit.",
            },
            "old_str": {
                "type": "string",
                "description": "The exact string to search for and replace.",
            },
            "new_str": {
                "type": "string",
                "description": "The replacement string.",
            },
        },
        "required": ["path", "old_str", "new_str"],
    }

    def run(  # type: ignore[override]
        self, path: str, old_str: str, new_str: str
    ) -> str:
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as fh:
                original = fh.read()
        except FileNotFoundError:
            return f"Error: file not found: {path}"
        except OSError as exc:
            return f"Error reading {path}: {exc}"

        if old_str not in original:
            return (
                f"Error: the string to replace was not found in {path}. "
                "Use read_file to verify the exact content."
            )

        updated = original.replace(old_str, new_str, 1)

        try:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(updated)
            return f"Successfully edited {path}."
        except OSError as exc:
            return f"Error writing {path}: {exc}"
