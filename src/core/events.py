from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

from models.messages import Message
from models.tools import ToolCall, ToolResult


EventType = Literal[
    "request_start",
    "message",
    "tool_call",
    "tool_result",
    "request_retry",
    "error",
    "request_end",
]


class StreamEvent(BaseModel):
    type: EventType
    message: Message | None = None
    tool_call: ToolCall | None = None
    tool_result: ToolResult | None = None
    turn: int | None = None
    stop_reason: str | None = None
    error: str | None = None
