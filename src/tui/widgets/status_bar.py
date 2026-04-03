"""Status bar widget with animated spinner."""

from __future__ import annotations

from typing import TYPE_CHECKING

from textual.containers import Horizontal
from textual.widgets import Static
from tui.config import DARK_THEME

if TYPE_CHECKING:
    from core.token_budget import TokenBudget

# Braille spinner frames
_SPINNER = ("⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏")

# USD per million tokens (input, output)
_PRICING: dict[str, tuple[float, float]] = {
    "claude-opus-4":     (15.0, 75.0),
    "claude-opus-4-5":   (15.0, 75.0),
    "claude-sonnet-4":   (3.0,  15.0),
    "claude-sonnet-4-5": (3.0,  15.0),
    "claude-sonnet-4-6": (3.0,  15.0),
    "claude-haiku-4":    (0.8,   4.0),
    "claude-haiku-4-5":  (0.8,   4.0),
}
_DEFAULT_PRICING = (3.0, 15.0)


def _get_pricing(model: str) -> tuple[float, float]:
    m = model.lower()
    for key, pricing in _PRICING.items():
        if key in m:
            return pricing
    return _DEFAULT_PRICING


class StatusBar(Horizontal):
    """Status bar: model │ cwd │ session │ tokens (cost) │ spinner."""

    DEFAULT_CSS = f"""
    StatusBar {{
        height: 1;
        background: {DARK_THEME.surface};
        color: {DARK_THEME.text_muted};
    }}
    #status-left {{
        width: auto;
        padding: 0 1;
    }}
    #status-cwd {{
        width: 1fr;
        padding: 0 1;
    }}
    #status-right {{
        width: auto;
        padding: 0 1;
    }}
    #status-spinner {{
        width: auto;
        padding: 0 1;
        color: {DARK_THEME.primary};
    }}
    """

    def __init__(
        self,
        cwd: str | None = None,
        model: str | None = None,
        session_id: str | None = None,
        *,
        name: str | None = None,
        id: str | None = None,
        classes: str | None = None,
    ) -> None:
        super().__init__(name=name, id=id, classes=classes)
        self._cwd = cwd
        self._model = model
        self._session_id = session_id
        self._processing = False
        self._token_budget: TokenBudget | None = None
        self._spinner_index = 0
        self._spinner_timer = None

    def compose(self):
        yield Static("", id="status-left")
        yield Static("", id="status-cwd")
        yield Static("", id="status-right")
        yield Static("", id="status-spinner")

    def on_mount(self) -> None:
        self._update_display()

    def _update_display(self) -> None:
        left = self.query_one("#status-left", Static)
        cwd_w = self.query_one("#status-cwd", Static)
        right = self.query_one("#status-right", Static)

        # Left: model
        parts: list[str] = []
        if self._model:
            parts.append(f"[dim]{self._truncate(self._model, 20)}[/dim]")
        left.update(" │ ".join(parts) if parts else "")

        # Centre: cwd
        if self._cwd:
            cwd_w.update(f"[dim]{self._truncate(self._cwd, 50)}[/dim]")
        else:
            cwd_w.update("")

        # Right: session + tokens + cost
        right_parts: list[str] = []
        if self._session_id:
            right_parts.append(f"[dim]{self._session_id[:8]}[/dim]")
        if self._token_budget is not None:
            pct = self._token_budget.usage_ratio * 100
            color = "red" if pct > 90 else ("yellow" if pct > 70 else "green")
            used = self._token_budget.total_tokens
            limit = self._token_budget.context_window
            token_str = f"[{color}]{used:,}/{limit:,} ({pct:.0f}%)[/{color}]"
            right_parts.append(token_str)

            # Cost estimate
            if self._model:
                in_price, out_price = _get_pricing(self._model)
                cost = (self._token_budget.input_tokens / 1_000_000) * in_price + \
                       (self._token_budget.output_tokens / 1_000_000) * out_price
                right_parts.append(f"[dim]~${cost:.3f}[/dim]")

        right.update(" │ ".join(right_parts) if right_parts else "")

    def _tick_spinner(self) -> None:
        if not self._processing:
            return
        frame = _SPINNER[self._spinner_index % len(_SPINNER)]
        self._spinner_index += 1
        try:
            spinner = self.query_one("#status-spinner", Static)
            spinner.update(f"[{DARK_THEME.primary}]{frame} Working…[/]")
        except Exception:
            pass

    def set_model(self, model: str) -> None:
        self._model = model
        self._update_display()

    def set_cwd(self, cwd: str) -> None:
        self._cwd = cwd
        self._update_display()

    def set_session(self, session_id: str) -> None:
        self._session_id = session_id
        self._update_display()

    def set_processing(self, processing: bool) -> None:
        self._processing = processing
        self._spinner_index = 0

        if processing:
            if self._spinner_timer is None:
                self._spinner_timer = self.set_interval(0.1, self._tick_spinner)
        else:
            if self._spinner_timer is not None:
                self._spinner_timer.stop()
                self._spinner_timer = None
            try:
                self.query_one("#status-spinner", Static).update("")
            except Exception:
                pass

    def set_token_budget(self, budget: TokenBudget) -> None:
        self._token_budget = budget
        self._update_display()

    @staticmethod
    def _truncate(text: str, max_len: int) -> str:
        if len(text) <= max_len:
            return text
        return text[: max_len - 1] + "…"
