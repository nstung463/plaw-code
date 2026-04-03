"""TUI permission approval dialog."""

from __future__ import annotations

from enum import auto, Enum
from typing import Any

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Label


class PermissionChoice(Enum):
    ALLOW = auto()
    DENY = auto()
    ALWAYS_ALLOW = auto()
    ALWAYS_DENY = auto()


class PermissionDialog(ModalScreen[PermissionChoice]):
    """Modal dialog for tool permission approval."""

    DEFAULT_CSS = """
    PermissionDialog {
        align: center middle;
    }
    PermissionDialog > Vertical {
        width: 64;
        height: auto;
        border: solid $warning;
        background: $surface;
        padding: 1 2;
    }
    PermissionDialog Label#title {
        text-style: bold;
        color: $warning;
        margin-bottom: 1;
    }
    PermissionDialog Label {
        margin-bottom: 0;
    }
    PermissionDialog Button {
        width: 100%;
        margin-top: 1;
    }
    """

    _CHOICE_MAP = {
        "allow": PermissionChoice.ALLOW,
        "always-allow": PermissionChoice.ALWAYS_ALLOW,
        "deny": PermissionChoice.DENY,
        "always-deny": PermissionChoice.ALWAYS_DENY,
    }

    def __init__(
        self,
        tool_name: str,
        description: str,
        input_data: dict[str, Any],
    ) -> None:
        super().__init__()
        self._tool_name = tool_name
        self._description = description
        # Truncate each value to avoid overflow
        input_str = ", ".join(
            f"{k}={repr(v)[:40]}" for k, v in input_data.items()
        )
        self._input_str = input_str or "(no arguments)"

    def compose(self) -> ComposeResult:
        with Vertical():
            yield Label("\u26a0 Permission Required", id="title")
            yield Label(f"Tool:  {self._tool_name}")
            yield Label(f"Info:  {self._description}")
            yield Label(f"Args:  {self._input_str}")
            yield Button("Allow once", id="allow", variant="success")
            yield Button("Always allow", id="always-allow", variant="success")
            yield Button("Deny", id="deny", variant="error")
            yield Button("Always deny", id="always-deny", variant="error")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        choice = self._CHOICE_MAP.get(event.button.id, PermissionChoice.DENY)
        self.dismiss(choice)
