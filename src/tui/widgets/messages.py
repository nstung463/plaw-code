"""Message widget classes."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.widget import Widget
from textual.widgets import Markdown, Static
from tui.config import DARK_THEME


# ── helpers ────────────────────────────────────────────────────────────────


def _truncate(text: str, limit: int) -> tuple[str, bool]:
    """Return (text, truncated).  Truncated means content was cut."""
    if len(text) <= limit:
        return text, False
    return text[:limit], True


# ── base ────────────────────────────────────────────────────────────────────


class MessageBase(Static):
    """Base class for message widgets."""

    DEFAULT_CSS = """
    MessageBase {
        height: auto;
        margin: 0 0 1 0;
        padding: 0 1 0 2;
        background: transparent;
    }
    """


# ── user message ─────────────────────────────────────────────────────────────


class UserMessage(MessageBase):
    """User message — green left border."""

    DEFAULT_CSS = f"""
    UserMessage {{
        color: {DARK_THEME.text};
        border-left: solid {DARK_THEME.user_message};
    }}
    """


# ── assistant message (supports in-place streaming) ──────────────────────────


class AssistantMessage(Widget):
    """Assistant message with Markdown rendering and in-place streaming."""

    DEFAULT_CSS = f"""
    AssistantMessage {{
        height: auto;
        margin: 0 0 1 0;
        padding: 0 1 0 2;
        background: transparent;
        border-left: solid {DARK_THEME.assistant_message};
    }}
    AssistantMessage Markdown {{
        background: transparent;
        padding: 0;
        margin: 0;
    }}
    AssistantMessage .streaming-cursor {{
        color: {DARK_THEME.primary};
    }}
    """

    def __init__(self, content: str = "", **kwargs) -> None:
        super().__init__(**kwargs)
        self._content = content
        self._streaming = False

    def compose(self) -> ComposeResult:
        yield Markdown(self._content or " ")

    def stream_chunk(self, content: str) -> None:
        """Update displayed content during streaming (call repeatedly)."""
        self._content = content
        self._streaming = True
        try:
            md = self.query_one(Markdown)
            md.update(content + " ▍")  # blinking-cursor feel
        except Exception:
            pass

    def finalize(self, content: str) -> None:
        """Finalise content once streaming is complete."""
        self._content = content
        self._streaming = False
        try:
            md = self.query_one(Markdown)
            md.update(content)
        except Exception:
            pass

    def update_content(self, content: str) -> None:
        """Replace content wholesale (non-streaming)."""
        self._content = content
        try:
            self.query_one(Markdown).update(content)
        except Exception:
            pass


# ── thinking block ─────────────────────────────────────────────────────────


class ThinkingMessage(Widget):
    """Collapsible thinking-block widget (∴ Thinking…).

    Click the header to expand / collapse the full thinking text.
    """

    DEFAULT_CSS = f"""
    ThinkingMessage {{
        height: auto;
        margin: 0 0 1 0;
        padding: 0 1 0 2;
        background: transparent;
        border-left: solid {DARK_THEME.text_muted};
    }}
    ThinkingMessage .thinking-header {{
        color: {DARK_THEME.text_muted};
        text-style: italic;
    }}
    ThinkingMessage .thinking-body {{
        color: {DARK_THEME.text_muted};
        display: none;
        padding: 0 0 0 2;
        text-style: italic;
    }}
    ThinkingMessage .thinking-body.expanded {{
        display: block;
    }}
    """

    def __init__(self, content: str = "", **kwargs) -> None:
        super().__init__(**kwargs)
        self._content = content
        self._expanded = False

    def compose(self) -> ComposeResult:
        yield Static("∴ Thinking… [dim](click to expand)[/dim]", classes="thinking-header")
        yield Static("", classes="thinking-body")

    def set_content(self, content: str) -> None:
        """Update the thinking text."""
        self._content = content
        try:
            body = self.query_one(".thinking-body", Static)
            body.update(content)
        except Exception:
            pass

    def on_click(self) -> None:
        """Toggle expanded/collapsed on click."""
        self._expanded = not self._expanded
        try:
            header = self.query_one(".thinking-header", Static)
            body = self.query_one(".thinking-body", Static)
            if self._expanded:
                header.update("∴ Thinking [dim](click to collapse)[/dim]")
                body.add_class("expanded")
                body.update(self._content)
            else:
                header.update("∴ Thinking… [dim](click to expand)[/dim]")
                body.remove_class("expanded")
        except Exception:
            pass


# ── compact boundary ─────────────────────────────────────────────────────────


class TurnSeparator(Static):
    """Thin horizontal rule drawn between conversation turns."""

    DEFAULT_CSS = f"""
    TurnSeparator {{
        height: 1;
        margin: 0 0 1 0;
        color: {DARK_THEME.border};
        text-style: dim;
    }}
    """

    def __init__(self, **kwargs) -> None:
        super().__init__("─" * 60, **kwargs)


class CompactBoundaryMessage(Static):
    """Visual separator indicating a conversation compaction point."""

    DEFAULT_CSS = f"""
    CompactBoundaryMessage {{
        height: 1;
        margin: 1 0;
        color: {DARK_THEME.text_muted};
        text-align: center;
        text-style: dim italic;
    }}
    """

    def __init__(self, **kwargs) -> None:
        super().__init__(
            "──────────────── ✻ Conversation compacted ────────────────",
            **kwargs,
        )


# ── system / error / app messages ────────────────────────────────────────────


class SystemMessage(MessageBase):
    """Informational system message — yellow left border, italic."""

    DEFAULT_CSS = f"""
    SystemMessage {{
        color: {DARK_THEME.text_muted};
        border-left: solid {DARK_THEME.system_message};
        text-style: italic;
    }}
    """


class ErrorMessage(MessageBase):
    """Error message — red left border."""

    DEFAULT_CSS = f"""
    ErrorMessage {{
        color: {DARK_THEME.error};
        border-left: solid {DARK_THEME.error};
    }}
    """


class AppMessage(MessageBase):
    """App / system info message — muted."""

    DEFAULT_CSS = f"""
    AppMessage {{
        color: {DARK_THEME.text_muted};
        border-left: solid {DARK_THEME.text_muted};
    }}
    """


# ── tool call message ─────────────────────────────────────────────────────────


class ToolCallMessage(Widget):
    """Tool-invocation message with formatted name + indented arguments."""

    DEFAULT_CSS = f"""
    ToolCallMessage {{
        height: auto;
        margin: 0 0 1 0;
        padding: 0 1 0 2;
        background: transparent;
        border-left: solid {DARK_THEME.tool_message};
    }}
    ToolCallMessage .tool-header {{
        color: {DARK_THEME.tool_message};
        text-style: bold;
    }}
    ToolCallMessage .tool-args {{
        color: {DARK_THEME.text_muted};
        padding: 0 0 0 2;
    }}
    """

    def __init__(self, tool_name: str, args: str = "", **kwargs) -> None:
        super().__init__(**kwargs)
        self._tool_name = tool_name
        self._args = args

    def compose(self) -> ComposeResult:
        yield Static(f"⚙ {self._tool_name}", classes="tool-header")
        if self._args:
            # Render each arg on its own line, indented
            lines = self._args.split(", ") if ", " in self._args else [self._args]
            formatted = "\n".join(f"  {line}" for line in lines)
            yield Static(formatted, classes="tool-args")


# ── tool result message ───────────────────────────────────────────────────────

_RESULT_PREVIEW = 300  # chars shown before truncation


class ToolResultMessage(Widget):
    """Tool-result message with expandable content.

    Shows the first 300 characters; click to toggle the full output.
    """

    DEFAULT_CSS = f"""
    ToolResultMessage {{
        height: auto;
        margin: 0 0 1 0;
        padding: 0 1 0 2;
        background: transparent;
        border-left: solid {DARK_THEME.tool_message};
    }}
    ToolResultMessage .result-header {{
        color: {DARK_THEME.text_muted};
        text-style: dim;
    }}
    ToolResultMessage .result-body {{
        color: {DARK_THEME.text_muted};
        padding: 0 0 0 2;
    }}
    """

    def __init__(self, content: str, **kwargs) -> None:
        super().__init__(**kwargs)
        self._full_content = content
        self._expanded = False

    def _preview(self) -> str:
        preview, truncated = _truncate(self._full_content, _RESULT_PREVIEW)
        if truncated:
            return preview + "…"
        return preview

    def compose(self) -> ComposeResult:
        preview, truncated = _truncate(self._full_content, _RESULT_PREVIEW)
        hint = " [dim](click to expand)[/dim]" if truncated else ""
        yield Static(f"↳ Result{hint}", classes="result-header")
        display = (preview + "…") if truncated else preview
        yield Static(display, classes="result-body")

    def on_click(self) -> None:
        if len(self._full_content) <= _RESULT_PREVIEW:
            return
        self._expanded = not self._expanded
        try:
            header = self.query_one(".result-header", Static)
            body = self.query_one(".result-body", Static)
            if self._expanded:
                header.update("↳ Result [dim](click to collapse)[/dim]")
                body.update(self._full_content)
            else:
                header.update("↳ Result [dim](click to expand)[/dim]")
                body.update(self._preview())
        except Exception:
            pass
