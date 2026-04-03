"""Welcome banner widget."""

from __future__ import annotations

from textual.widgets import Static
from tui.config import DARK_THEME


class WelcomeBanner(Static):
    """Compact welcome banner showing session / model info."""

    DEFAULT_CSS = f"""
    WelcomeBanner {{
        height: auto;
        padding: 1 2;
        background: {DARK_THEME.surface};
        color: {DARK_THEME.text_muted};
    }}
    """

    def __init__(
        self,
        session_id: str | None = None,
        model: str | None = None,
        *,
        name: str | None = None,
        id: str | None = None,
        classes: str | None = None,
    ) -> None:
        super().__init__(name=name, id=id, classes=classes)
        self._session_id = session_id
        self._model = model

    def on_mount(self) -> None:
        self._update_content()

    def _update_content(self) -> None:
        model_str = (
            f"[{DARK_THEME.secondary}]{self._model}[/]"
            if self._model
            else f"[dim]no model[/dim]"
        )
        session_str = (
            f"[{DARK_THEME.primary}]{self._session_id[:8]}…[/]"
            if self._session_id
            else "[dim]new session[/dim]"
        )
        self.update(
            f"plaw-code  │  model: {model_str}  │  session: {session_str}\n"
            f"[dim]/help · F1  │  Tab autocomplete  │  ↑↓ history  │  Ctrl+L clear  │  Ctrl+T thinking[/dim]"
        )

    def set_session(self, session_id: str) -> None:
        self._session_id = session_id
        self._update_content()

    def set_model(self, model: str) -> None:
        self._model = model
        self._update_content()
