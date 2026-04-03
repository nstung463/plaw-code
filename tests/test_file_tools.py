from __future__ import annotations

from pathlib import Path

from langchain_core.messages import AIMessage

from core.query_engine import QueryEngine
from models.messages import Message
from permissions.adapter import BypassApprovalAdapter
from testing_support import ScriptedChatModel, ScriptedProvider
from tools.file_edit import FileEditInput, FileEditTool
from tools.file_read import FileReadInput, FileReadTool
from tools.file_write import FileWriteInput, FileWriteTool
from tools.registry import ToolRegistry


def test_file_read_tool_reads_text_file(tmp_path: Path) -> None:
    path = tmp_path / "notes.txt"
    path.write_text("hello world", encoding="utf-8")
    tool = FileReadTool(tmp_path)

    result = tool.execute(FileReadInput(path="notes.txt"))

    assert result.is_error is False
    assert result.content == "hello world"


def test_file_read_tool_rejects_outside_workspace(tmp_path: Path) -> None:
    tool = FileReadTool(tmp_path)

    result = tool.execute(FileReadInput(path="../outside.txt"))

    assert result.is_error is True
    assert "escapes workspace" in result.content


def test_file_write_tool_creates_file(tmp_path: Path) -> None:
    tool = FileWriteTool(tmp_path)

    result = tool.execute(FileWriteInput(path="nested/file.txt", content="abc"))

    assert result.is_error is False
    assert (tmp_path / "nested" / "file.txt").read_text(encoding="utf-8") == "abc"
    assert "Wrote" in result.content


def test_file_edit_tool_replaces_exactly_one_match(tmp_path: Path) -> None:
    path = tmp_path / "edit.txt"
    path.write_text("alpha beta gamma", encoding="utf-8")
    tool = FileEditTool(tmp_path)

    result = tool.execute(
        FileEditInput(path="edit.txt", old_text="beta", new_text="delta")
    )

    assert result.is_error is False
    assert path.read_text(encoding="utf-8") == "alpha delta gamma"


def test_file_edit_tool_errors_on_no_match(tmp_path: Path) -> None:
    path = tmp_path / "edit.txt"
    path.write_text("alpha beta gamma", encoding="utf-8")
    tool = FileEditTool(tmp_path)

    result = tool.execute(
        FileEditInput(path="edit.txt", old_text="missing", new_text="delta")
    )

    assert result.is_error is True
    assert "No match found" in result.content


def test_file_edit_tool_errors_on_multiple_matches(tmp_path: Path) -> None:
    path = tmp_path / "edit.txt"
    path.write_text("x x x", encoding="utf-8")
    tool = FileEditTool(tmp_path)

    result = tool.execute(FileEditInput(path="edit.txt", old_text="x", new_text="y"))

    assert result.is_error is True
    assert "ambiguous" in result.content


def test_query_engine_can_invoke_file_read_tool(tmp_path: Path) -> None:
    path = tmp_path / "notes.txt"
    path.write_text("workspace data", encoding="utf-8")
    model = ScriptedChatModel(
        responses=[
            AIMessage(
                content="",
                tool_calls=[{"name": "file_read", "args": {"path": "notes.txt"}, "id": "call_1"}],
            ),
            AIMessage(content="done"),
        ],
        seen_messages=[],
    )
    engine = QueryEngine(
        ScriptedProvider(model),
        tool_registry=ToolRegistry([FileReadTool(tmp_path)]),
        workspace_root=tmp_path,
        approval_adapter=BypassApprovalAdapter(),
    )

    events = list(engine.run([Message(role="user", content="read file")], thread_id="t1"))

    assert [event.type for event in events] == [
        "request_start",
        "message",
        "tool_call",
        "tool_result",
        "message",
        "request_end",
    ]
    assert events[3].tool_result is not None
    assert events[3].tool_result.content == "workspace data"
