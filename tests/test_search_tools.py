from __future__ import annotations

from pathlib import Path

from tools.glob_search import GlobSearchInput, GlobSearchTool
from tools.grep_search import GrepSearchInput, GrepSearchTool


def test_glob_search_tool_lists_matching_files(tmp_path: Path) -> None:
    (tmp_path / "a.py").write_text("print('a')", encoding="utf-8")
    (tmp_path / "b.txt").write_text("b", encoding="utf-8")
    tool = GlobSearchTool(tmp_path)

    result = tool.execute(GlobSearchInput(pattern="*.py"))

    assert result.is_error is False
    assert result.content == "a.py"


def test_grep_search_tool_finds_matches(tmp_path: Path) -> None:
    (tmp_path / "a.py").write_text("hello world\nneedle here", encoding="utf-8")
    (tmp_path / "b.py").write_text("nothing", encoding="utf-8")
    tool = GrepSearchTool(tmp_path)

    result = tool.execute(GrepSearchInput(pattern="needle", glob="*.py"))

    assert result.is_error is False
    assert "needle here" in result.content
    assert result.metadata["engine"] in {"rg", "python"}


def test_grep_search_tool_returns_empty_when_no_matches(tmp_path: Path) -> None:
    (tmp_path / "a.py").write_text("hello world", encoding="utf-8")
    tool = GrepSearchTool(tmp_path)

    result = tool.execute(GrepSearchInput(pattern="needle", glob="*.py"))

    assert result.is_error is False
    assert result.content == ""
