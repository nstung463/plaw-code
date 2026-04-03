from __future__ import annotations

from abc import ABC, abstractmethod

from langchain_core.language_models.chat_models import BaseChatModel


class ProviderError(Exception):
    def __init__(self, message: str, *, retryable: bool = False) -> None:
        super().__init__(message)
        self.retryable = retryable


class Provider(ABC):
    @abstractmethod
    def get_chat_model(self) -> BaseChatModel:
        raise NotImplementedError

    def is_retryable_error(self, exc: Exception) -> bool:
        return isinstance(exc, ProviderError) and exc.retryable
