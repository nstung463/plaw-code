"""Tests for plaw.tools — file editing and shell tools."""

from __future__ import annotations

import os
import subprocess
import pytest

from plaw.tools.file_edit import ReadFileTool, WriteFileTool, EditFileTool
from plaw.tools.shell import ShellTool
from plaw.tools.base import Tool


# ---------------------------------------------------------------------------
# Tool base-class helpers
# ---------------------------------------------------------------------------

class _ConcreteEchoTool(Tool):
    name = "echo"
    description = "Echoes input back."
    parameters = {
        "type": "object",
        "properties": {"text": {"type": "string"}},
        "required": ["text"],
    }

    def run(self, text: str) -> str:
        return text


def test_tool_to_openai_schema():
    tool = _ConcreteEchoTool()
    schema = tool.to_openai_schema()
    assert schema["type"] == "function"
    assert schema["function"]["name"] == "echo"
    assert "parameters" in schema["function"]


def test_tool_with_no_name_raises_on_register():
    from plaw.agent import Agent

    class _Nameless(Tool):
        name = ""
        description = "x"
        def run(self, **kwargs):
            return ""

    agent = Agent(client=None, tools=[])
    with pytest.raises(ValueError, match="no name"):
        agent.register_tool(_Nameless())


# ---------------------------------------------------------------------------
# ReadFileTool
# ---------------------------------------------------------------------------

def test_read_file_returns_content(tmp_path):
    f = tmp_path / "hello.txt"
    f.write_text("hello world")
    tool = ReadFileTool()
    result = tool.run(path=str(f))
    assert result == "hello world"


def test_read_file_missing_file():
    tool = ReadFileTool()
    result = tool.run(path="/nonexistent/path/file.txt")
    assert "not found" in result.lower()


def test_read_empty_file(tmp_path):
    f = tmp_path / "empty.txt"
    f.write_text("")
    tool = ReadFileTool()
    result = tool.run(path=str(f))
    assert "empty" in result.lower()


# ---------------------------------------------------------------------------
# WriteFileTool
# ---------------------------------------------------------------------------

def test_write_file_creates_file(tmp_path):
    out = tmp_path / "output.txt"
    tool = WriteFileTool()
    result = tool.run(path=str(out), content="new content")
    assert "successfully" in result.lower()
    assert out.read_text() == "new content"


def test_write_file_overwrites_existing(tmp_path):
    f = tmp_path / "existing.txt"
    f.write_text("old content")
    tool = WriteFileTool()
    tool.run(path=str(f), content="new content")
    assert f.read_text() == "new content"


def test_write_file_creates_parent_dirs(tmp_path):
    out = tmp_path / "a" / "b" / "c.txt"
    tool = WriteFileTool()
    result = tool.run(path=str(out), content="nested")
    assert "successfully" in result.lower()
    assert out.read_text() == "nested"


# ---------------------------------------------------------------------------
# EditFileTool
# ---------------------------------------------------------------------------

def test_edit_file_replaces_string(tmp_path):
    f = tmp_path / "code.py"
    f.write_text("x = 1\ny = 2\n")
    tool = EditFileTool()
    result = tool.run(path=str(f), old_str="x = 1", new_str="x = 99")
    assert "successfully" in result.lower()
    assert f.read_text() == "x = 99\ny = 2\n"


def test_edit_file_string_not_found(tmp_path):
    f = tmp_path / "code.py"
    f.write_text("x = 1\n")
    tool = EditFileTool()
    result = tool.run(path=str(f), old_str="z = 999", new_str="z = 0")
    assert "not found" in result.lower() or "error" in result.lower()


def test_edit_file_missing_file():
    tool = EditFileTool()
    result = tool.run(path="/nonexistent.py", old_str="x", new_str="y")
    assert "not found" in result.lower() or "error" in result.lower()


def test_edit_file_only_replaces_first_occurrence(tmp_path):
    f = tmp_path / "dupe.txt"
    f.write_text("abc abc abc")
    tool = EditFileTool()
    tool.run(path=str(f), old_str="abc", new_str="XYZ")
    assert f.read_text() == "XYZ abc abc"


# ---------------------------------------------------------------------------
# ShellTool
# ---------------------------------------------------------------------------

def test_shell_tool_runs_command():
    tool = ShellTool()
    result = tool.run(command="echo hello")
    assert "hello" in result


def test_shell_tool_captures_exit_code():
    tool = ShellTool()
    result = tool.run(command="exit 42")
    assert "42" in result


def test_shell_tool_captures_stderr():
    tool = ShellTool()
    result = tool.run(command="echo error_msg >&2")
    assert "error_msg" in result


def test_shell_tool_timeout(monkeypatch):
    """Simulate a timeout by monkeypatching subprocess.run."""

    def _fake_run(*args, **kwargs):
        raise subprocess.TimeoutExpired(cmd="sleep 100", timeout=60)

    monkeypatch.setattr(subprocess, "run", _fake_run)
    tool = ShellTool()
    result = tool.run(command="sleep 100")
    assert "timed out" in result.lower()


def test_shell_tool_truncates_long_output(monkeypatch):
    """Verify output longer than _MAX_OUTPUT_CHARS is truncated."""
    from plaw.tools import shell as shell_mod

    big_output = "x" * (shell_mod._MAX_OUTPUT_CHARS + 500)

    class _FakeResult:
        stdout = big_output
        stderr = ""
        returncode = 0

    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: _FakeResult())
    tool = ShellTool()
    result = tool.run(command="anything")
    assert "truncated" in result.lower()
    assert len(result) < len(big_output)


def test_shell_tool_workdir(tmp_path):
    tool = ShellTool()
    result = tool.run(command="pwd", workdir=str(tmp_path))
    assert str(tmp_path) in result
