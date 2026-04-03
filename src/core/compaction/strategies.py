"""Compaction strategies for reducing conversation history."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

from models.messages import Message

if TYPE_CHECKING:
    from providers.base import Provider


class CompactionStrategy(ABC):
    """Base class for compaction strategies."""

    @abstractmethod
    async def compact(
        self,
        messages: list[Message],
        preserve_recent: int,
        target_tokens: int,
    ) -> list[Message]:
        """Compact messages to fit target token budget.

        Args:
            messages: Full message history
            preserve_recent: Number of recent messages to keep
            target_tokens: Target token count after compaction

        Returns:
            Compacted message list
        """
        ...


class ReactiveCompactStrategy(CompactionStrategy):
    """Summarize old messages into compact form.

    Strategy:
    1. Preserve system message (index 0)
    2. Preserve recent N messages
    3. Summarize everything in between
    4. Return: [system, summary_msg, *recent_messages]
    """

    def __init__(self, provider: Provider) -> None:
        """Initialize strategy with provider for summarization.

        Args:
            provider: LLM provider for generating summaries
        """
        self.provider = provider

    async def compact(
        self,
        messages: list[Message],
        preserve_recent: int,
        target_tokens: int,
    ) -> list[Message]:
        """Compact by summarizing old messages.

        Args:
            messages: Full message history
            preserve_recent: Number of recent messages to keep
            target_tokens: Target token count (unused in this strategy)

        Returns:
            Compacted message list
        """
        # Nothing to compact if we have too few messages
        if len(messages) <= preserve_recent + 1:
            return messages

        # Separate messages into system, old, and recent
        system_msg = messages[0] if messages else None
        if system_msg and system_msg.role == "system":
            if len(messages) > preserve_recent:
                old_messages = messages[1:-preserve_recent]
            else:
                old_messages = []
            recent_messages = messages[-preserve_recent:]
        else:
            # No system message
            if len(messages) > preserve_recent:
                old_messages = messages[:-preserve_recent]
            else:
                old_messages = []
            recent_messages = messages[-preserve_recent:]
            system_msg = None

        # If no old messages to compact, return as-is
        if not old_messages:
            return messages

        # Summarize old messages
        summary_text = await self._summarize_messages(old_messages)

        # Create summary message
        summary_msg = Message(
            role="assistant",
            content=f"[COMPACTED HISTORY]\n{summary_text}",
            metadata={"compacted_count": len(old_messages)},
        )

        # Rebuild message list
        result = []
        if system_msg:
            result.append(system_msg)
        result.append(summary_msg)
        result.extend(recent_messages)

        return result

    async def _summarize_messages(self, messages: list[Message]) -> str:
        """Call LLM to create compact summary.

        Args:
            messages: Messages to summarize

        Returns:
            Summary text
        """
        # Build history text
        history_lines = []
        for msg in messages:
            history_lines.append(f"{msg.role}: {msg.content}")

        history_text = "\n\n".join(history_lines)

        # Create summary prompt
        prompt = f"""Summarize this conversation history in 3-5 paragraphs:

{history_text}

Focus on:
- Key decisions made
- Important context established
- Files modified
- Problems solved

Keep the summary under 500 tokens."""

        # Call provider to generate summary
        chat_model = self.provider.get_chat_model()
        response = await chat_model.ainvoke([{"role": "user", "content": prompt}])

        # Extract text content
        if hasattr(response, "content"):
            return str(response.content)
        return str(response)
