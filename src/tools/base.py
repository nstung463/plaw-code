from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel

from models.tools import ToolResult


class EmptyToolInput(BaseModel):
    pass


class ToolMetadata(dict[str, Any]):
    """Helper class for tool metadata."""
    pass


class BaseTool(ABC):
    name: str
    description: str
    input_model: type[BaseModel] = EmptyToolInput
    concurrency_safe: bool = False
    mutates_state: bool = False

    @abstractmethod
    def execute(self, tool_input: BaseModel) -> ToolResult:
        raise NotImplementedError
