"""Multi-line chat input widget backed by TextArea."""

from __future__ import annotations

from textual.message import Message
from textual.widget import Widget
from textual.app import ComposeResult
from textual.widgets import Static, TextArea
from tui.config import DARK_THEME


class ChatInput(Widget):
    """Chat input widget.

    * Enter          → submit
    * Shift+Enter    → insert newline
    * Ctrl+Enter     → insert newline (alternative)
    * Tab            → slash command cycle-complete
    * Up             → history-up  (only on first line)
    * Down           → history-down (only on last line)
    """

    # ── Public messages ──────────────────────────────────────────────────

    class Submitted(Message):
        """Posted when the user submits the prompt."""
        def __init__(self, value: str) -> None:
            super().__init__()
            self.value = value

    class HistoryUp(Message):
        """User pressed Up on the first line — navigate history backwards."""
        def __init__(self, current: str) -> None:
            super().__init__()
            self.current = current

    class HistoryDown(Message):
        """User pressed Down on the last line — navigate history forwards."""
        pass

    class CompleteSlash(Message):
        """User pressed Tab — attempt slash-command completion."""
        def __init__(self, partial: str) -> None:
            super().__init__()
            self.partial = partial

    # ── CSS ──────────────────────────────────────────────────────────────

    DEFAULT_CSS = f"""
    ChatInput {{
        height: auto;
        min-height: 3;
        max-height: 12;
        background: {DARK_THEME.surface};
        padding: 0;
        layout: vertical;
    }}

    ChatInput #chat-row {{
        height: auto;
        min-height: 3;
        layout: horizontal;
    }}

    ChatInput #prompt {{
        color: {DARK_THEME.primary};
        width: auto;
        padding: 1 1 0 0;
        content-align: left top;
    }}

    ChatInput TextArea {{
        width: 1fr;
        min-height: 1;
        height: auto;
        max-height: 10;
        background: {DARK_THEME.surface_light};
        color: {DARK_THEME.text};
        border: tall {DARK_THEME.border};
        padding: 0 1;
    }}

    ChatInput TextArea:focus {{
        border: tall {DARK_THEME.primary};
    }}

    ChatInput #input-hint {{
        height: 1;
        color: {DARK_THEME.text_muted};
        text-style: dim;
        padding: 0 1;
        content-align: right middle;
    }}
    """

    def __init__(self, prompt: str = ">>>") -> None:
        super().__init__()
        self._prompt = prompt
        self._completer_index = 0
        self._last_partial: str = ""

    def compose(self) -> ComposeResult:
        from textual.containers import Horizontal
        with Horizontal(id="chat-row"):
            yield Static(self._prompt, id="prompt")
            yield TextArea(id="input-ta", tab_behavior="focus", show_line_numbers=False)
        yield Static("", id="input-hint")

    def on_mount(self) -> None:
        self._textarea.focus()

    # ── Internal helpers ─────────────────────────────────────────────────

    @property
    def _textarea(self) -> TextArea:
        return self.query_one("#input-ta", TextArea)

    def _update_hint(self) -> None:
        text = self._textarea.text
        chars = len(text)
        lines = text.count("\n") + 1
        if chars == 0:
            hint = "Enter to send · Shift+Enter for newline · Tab completes /command"
        elif lines > 1:
            hint = f"{chars} chars · {lines} lines · Enter to send"
        else:
            hint = f"{chars} chars"
        try:
            self.query_one("#input-hint", Static).update(f"[dim]{hint}[/dim]")
        except Exception:
            pass

    # ── Key handling ─────────────────────────────────────────────────────

    def on_key(self, event) -> None:
        key = event.key
        ta = self._textarea

        if key == "enter":
            event.stop()
            event.prevent_default()
            text = ta.text
            if text.strip():
                self.post_message(self.Submitted(text))
            return

        if key in ("shift+enter", "ctrl+enter"):
            event.stop()
            event.prevent_default()
            ta.insert("\n")
            self._update_hint()
            return

        if key == "tab":
            event.stop()
            event.prevent_default()
            self._do_tab_complete()
            return

        if key == "up":
            row, _ = ta.cursor_location
            if row == 0:
                event.stop()
                event.prevent_default()
                self.post_message(self.HistoryUp(ta.text))
            return

        if key == "down":
            row, _ = ta.cursor_location
            last_row = ta.text.count("\n")
            if row >= last_row:
                event.stop()
                event.prevent_default()
                self.post_message(self.HistoryDown())
            return

    def on_text_area_changed(self, event: TextArea.Changed) -> None:
        self._update_hint()

    def _do_tab_complete(self) -> None:
        from tui.history import Completer
        ta = self._textarea
        # Grab the current line up to the cursor
        row, col = ta.cursor_location
        lines = ta.text.split("\n")
        current_line = lines[row] if row < len(lines) else ""
        partial = current_line[:col]

        if not partial.startswith("/"):
            return

        # Simple cycle completer
        from tui.slash_registry import ALL_AUTOCOMPLETE_STRINGS
        matches = [c for c in ALL_AUTOCOMPLETE_STRINGS if c.startswith(partial.lower())]
        if not matches:
            return

        if partial != self._last_partial:
            self._last_partial = partial
            self._completer_index = 0

        completed = matches[self._completer_index % len(matches)]
        self._completer_index += 1

        # Replace the current line with the completed command
        lines[row] = completed + lines[row][col:]
        ta.load_text("\n".join(lines))
        # Move cursor to end of completed word
        ta.move_cursor((row, len(completed)), select=False)

    # ── Public API (backward-compatible with old Input-based ChatInput) ──

    def clear(self) -> None:
        self._textarea.load_text("")
        self._last_partial = ""
        self._completer_index = 0
        self._update_hint()

    @property
    def value(self) -> str:
        return self._textarea.text

    @value.setter
    def value(self, val: str) -> None:
        self._textarea.load_text(val)
        # Move cursor to end of text
        lines = val.split("\n")
        last_row = len(lines) - 1
        last_col = len(lines[-1]) if lines else 0
        try:
            self._textarea.move_cursor((last_row, last_col), select=False)
        except Exception:
            pass
        self._update_hint()

    def focus(self) -> None:  # type: ignore[override]
        self._textarea.focus()
