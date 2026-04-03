"""AI-powered session summary command."""

from __future__ import annotations

from typing import Any, Callable

from commands.models import Command


def handle_summary(
    args: str, context: dict[str, Any], on_done: Callable[[str | None], None]
) -> None:
    """Generate a summary of the current session using the provider."""
    history_store = context.get("history_store")
    session_id = context.get("session_id")
    provider = context.get("provider")

    if not history_store or not session_id:
        on_done("No active session to summarize.")
        return

    messages = history_store.load(session_id)
    # Filter to user/assistant messages only
    conversation = [m for m in messages if m.role in ("user", "assistant")]

    if not conversation:
        on_done("No conversation to summarize yet.")
        return

    # Build a concise history text (truncate long messages)
    history_lines: list[str] = []
    for msg in conversation:
        content = msg.content if isinstance(msg.content, str) else str(msg.content)
        snippet = content[:400] + "..." if len(content) > 400 else content
        history_lines.append(f"{msg.role}: {snippet}")

    history_text = "\n\n".join(history_lines)

    if provider is None:
        # Fallback: manual summary without AI
        on_done(
            f"Session Summary (no provider):\n"
            f"  Messages: {len(conversation)}\n"
            f"  Session ID: {session_id}"
        )
        return

    summary_prompt = (
        "Summarize this conversation in 2-3 concise paragraphs. Focus on:\n"
        "- Main topics discussed\n"
        "- Key decisions or conclusions\n"
        "- Files or code modified\n"
        "- Current status / next steps\n\n"
        f"Conversation:\n{history_text}"
    )

    try:
        import asyncio
        from langchain_core.messages import HumanMessage

        async def _summarize() -> str:
            resp = await provider.ainvoke([HumanMessage(content=summary_prompt)])
            content = resp.content if hasattr(resp, "content") else None
            return str(content) if content is not None else str(resp)

        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor() as pool:
                    future = pool.submit(asyncio.run, _summarize())
                    summary = future.result()
            else:
                summary = loop.run_until_complete(_summarize())
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            summary = loop.run_until_complete(_summarize())

        on_done(f"Session Summary:\n\n{summary}")
    except Exception as exc:
        on_done(f"Failed to generate summary: {exc}")


COMMAND = Command(
    name="summary",
    description="Generate an AI-powered summary of the current session",
    handler=handle_summary,
)
