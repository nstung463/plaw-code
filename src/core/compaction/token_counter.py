"""Token counting utilities for different model providers."""

from __future__ import annotations

import json
from typing import Any

from models.messages import Message

try:
    import tiktoken
    TIKTOKEN_AVAILABLE = True
except ImportError:
    TIKTOKEN_AVAILABLE = False


class TokenCounter:
    """Count tokens for different model providers."""

    def __init__(self) -> None:
        """Initialize token counter with provider-specific encoders."""
        self.encoders: dict[str, Any] = {}
        if TIKTOKEN_AVAILABLE:
            try:
                self.encoders["openai"] = tiktoken.encoding_for_model("gpt-4")
            except Exception:
                self.encoders["openai"] = tiktoken.get_encoding("cl100k_base")

    def count_messages(
        self,
        messages: list[Message],
        model: str = "claude-sonnet-4",
    ) -> int:
        """Count total tokens in message list.

        Args:
            messages: List of messages to count
            model: Model name for provider-specific counting

        Returns:
            Total token count
        """
        provider = self._detect_provider(model)
        total = 0

        for msg in messages:
            total += self.count_message_tokens(msg, provider)

        return total

    def count_message_tokens(self, message: Message, provider: str = "claude") -> int:
        """Count tokens in a single message.

        Args:
            message: Message to count
            provider: Provider name (claude, openai, gemini)

        Returns:
            Token count for this message
        """
        # Base overhead for message formatting (role, structure)
        base_tokens = 4

        # Content tokens
        content_tokens = self._count_text_tokens(message.content, provider)

        # Tool call tokens (if present)
        tool_tokens = 0
        if message.metadata and "tool_calls" in message.metadata:
            tool_calls = message.metadata["tool_calls"]
            if isinstance(tool_calls, list):
                for tc in tool_calls:
                    tool_tokens += self._count_text_tokens(
                        json.dumps(tc), provider
                    )

        return base_tokens + content_tokens + tool_tokens

    def _count_text_tokens(self, text: str, provider: str) -> int:
        """Count tokens in text string.

        Args:
            text: Text to count
            provider: Provider name

        Returns:
            Token count
        """
        if provider == "openai" and "openai" in self.encoders:
            return len(self.encoders["openai"].encode(text))

        # Fallback: rough estimate (1 token ≈ 4 chars for English)
        return len(text) // 4

    def _detect_provider(self, model: str) -> str:
        """Detect provider from model name.

        Args:
            model: Model name

        Returns:
            Provider name (claude, openai, gemini)
        """
        model_lower = model.lower()
        if "gpt" in model_lower or "openai" in model_lower:
            return "openai"
        elif "gemini" in model_lower or "google" in model_lower:
            return "gemini"
        else:
            return "claude"
