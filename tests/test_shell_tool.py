from __future__ import annotations

from pathlib import Path

from tools.shell_command import ShellCommandInput, ShellCommandTool


def test_shell_command_tool_runs_in_workspace_root(tmp_path: Path) -> None:
    tool = ShellCommandTool(tmp_path)

    result = tool.execute(ShellCommandInput(command="Get-Location"))

    assert result.is_error is False
    assert "STDOUT:" in result.content
    assert result.metadata["cwd"] == str(tmp_path)


def test_shell_command_tool_returns_non_zero_exit_as_error(tmp_path: Path) -> None:
    tool = ShellCommandTool(tmp_path)

    result = tool.execute(
        ShellCommandInput(command="Write-Error 'boom'; exit 1")
    )

    assert result.is_error is True
    assert result.metadata["returncode"] != 0
