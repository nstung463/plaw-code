from pydantic import BaseModel

from core.tool_orchestrator import partition_tool_calls
from models.tools import ToolCall, ToolResult
from tools.base import BaseTool
from tools.registry import ToolRegistry


class DummyInput(BaseModel):
    value: str = "ok"


class ReadTool(BaseTool):
    name = "read"
    description = "read"
    input_model = DummyInput
    concurrency_safe = True

    def execute(self, tool_input: BaseModel) -> ToolResult:
        return ToolResult(tool_call_id="1", name=self.name, content="read")


class WriteTool(BaseTool):
    name = "write"
    description = "write"
    input_model = DummyInput
    concurrency_safe = False

    def execute(self, tool_input: BaseModel) -> ToolResult:
        return ToolResult(tool_call_id="2", name=self.name, content="write")


def test_partition_tool_calls_groups_consecutive_safe_reads() -> None:
    registry = ToolRegistry([ReadTool(), WriteTool()])
    calls = [
        ToolCall(id="1", name="read"),
        ToolCall(id="2", name="read"),
        ToolCall(id="3", name="write"),
        ToolCall(id="4", name="read"),
    ]

    batches = partition_tool_calls(calls, registry)

    assert [(safe, [call.id for call in batch]) for safe, batch in batches] == [
        (True, ["1", "2"]),
        (False, ["3"]),
        (True, ["4"]),
    ]
