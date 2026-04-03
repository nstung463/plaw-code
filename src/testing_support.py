from __future__ import annotations

from typing import Any, Sequence

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import BaseMessage
from langchain_core.runnables import Runnable
from pydantic import BaseModel, PrivateAttr

from models.tools import ToolResult
from providers.base import Provider, ProviderError
from tools.base import BaseTool


class ScriptedChatModel(FakeMessagesListChatModel):
    seen_messages: list[list[BaseMessage]] = []
    _failures: dict[int, Exception] = PrivateAttr(default_factory=dict)

    def __init__(self, **data: Any) -> None:
        failures = data.pop("failures", None)
        super().__init__(**data)
        self._failures = failures or {}

    def bind_tools(
        self,
        tools: Sequence[dict[str, Any] | type | Any],
        *,
        tool_choice: str | None = None,
        **kwargs: Any,
    ) -> Runnable:
        return self

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any | None = None,
        **kwargs: Any,
    ):
        call_index = len(self.seen_messages)
        self.seen_messages.append(messages)
        if call_index in self._failures:
            raise self._failures[call_index]
        response = self.responses[self.i]
        if self.i < len(self.responses) - 1:
            self.i += 1
        from langchain_core.outputs import ChatGeneration, ChatResult

        return ChatResult(generations=[ChatGeneration(message=response)])


class ScriptedProvider(Provider):
    def __init__(self, model: BaseChatModel) -> None:
        self.model = model

    def get_chat_model(self) -> BaseChatModel:
        return self.model

    def is_retryable_error(self, exc: Exception) -> bool:
        return isinstance(exc, ProviderError) and exc.retryable


class UpperInput(BaseModel):
    text: str


class UpperTool(BaseTool):
    name = "upper"
    description = "Uppercase text."
    input_model = UpperInput
    concurrency_safe = True

    def execute(self, tool_input: BaseModel) -> ToolResult:
        assert isinstance(tool_input, UpperInput)
        return ToolResult(
            tool_call_id="ignored",
            name=self.name,
            content=tool_input.text.upper(),
        )
