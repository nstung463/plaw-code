"""Textual TUI application for plaw-code."""

from __future__ import annotations

from pathlib import Path

from core.app import PlawCodeApp
from permissions.adapter import ApprovalAdapter, TUIApprovalAdapter
from permissions.models import ToolPermissionContext
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Container, VerticalScroll
from textual.theme import Theme
from tui.config import DEFAULT_THEME, THEMES
from tui.tui_actions import ActionHandler
from tui.tui_commands import CommandHandler
from tui.tui_input_processor import InputProcessor
from tui.tui_query import QueryExecutor
from tui.tui_styles import TUI_CSS
from tui.slash_registry import is_clear_command
from tui.themes import get_css_variables, get_theme
from tui.widgets import (
    AssistantMessage,
    ChatInput,
    CompactBoundaryMessage,
    ErrorMessage,
    StatusBar,
    SystemMessage,
    ThinkingMessage,
    ToolCallMessage,
    ToolResultMessage,
    TurnSeparator,
    UserMessage,
    WelcomeBanner,
)


class ClaudeTUI(App[None]):
    """Textual TUI for interactive plaw-code sessions."""

    CSS = TUI_CSS

    BINDINGS = [
        Binding("ctrl+c", "cancel", "Cancel", show=False),
        Binding("ctrl+l", "clear", "Clear screen", show=False),
        Binding("escape", "cancel", "Cancel", show=False),
        Binding("f1", "help", "Help", show=True),
        Binding("ctrl+t", "toggle_thinking", "Toggle thinking", show=False),
    ]

    def __init__(
        self,
        data_dir: Path,
        workspace_root: Path | None = None,
        permission_context: ToolPermissionContext | None = None,
        approval_adapter: ApprovalAdapter | None = None,
        session_id: str | None = None,
        theme_name: str = DEFAULT_THEME,
    ) -> None:
        super().__init__()
        self.data_dir = data_dir
        self.workspace_root = (workspace_root or Path.cwd()).resolve()
        self._session_id = session_id
        self._theme_name = theme_name
        self._current_model: str | None = None

        self._approval_adapter = approval_adapter or TUIApprovalAdapter(self)
        self._app = PlawCodeApp(
            data_dir,
            workspace_root=self.workspace_root,
            permission_context=permission_context or ToolPermissionContext(),
            approval_adapter=self._approval_adapter,
        )

        self._history = self._app.history
        self._cmd_handler = CommandHandler(
            self._app, self.workspace_root, self.data_dir
        )
        self._query_executor = QueryExecutor(self._app)
        self._action_handler = ActionHandler(self._history)
        self._input_processor = InputProcessor(
            self._cmd_handler,
            self._query_executor,
            current_session_fn=lambda: self._session_id,
            clear_messages_fn=self._clear_messages_widget,
        )

        self._register_themes()

    def _register_themes(self) -> None:
        for name, colors in THEMES.items():
            css_vars = get_css_variables(colors)
            self.register_theme(
                Theme(
                    name=name,
                    primary=colors.primary,
                    secondary=colors.secondary,
                    accent=colors.accent,
                    foreground=colors.text,
                    background=colors.bg,
                    surface=colors.surface,
                    panel=colors.surface_light,
                    warning=colors.warning,
                    error=colors.error,
                    success=colors.success,
                    dark=(name == "dark"),
                    variables=css_vars,
                )
            )

    def get_css_variable_defaults(self) -> dict[str, str]:
        colors = get_theme(self._theme_name)
        return get_css_variables(colors)

    def compose(self) -> ComposeResult:
        with Container(id="main-container"):
            with VerticalScroll(id="chat"):
                yield WelcomeBanner(
                    session_id=self._session_id,
                    model=self._current_model,
                    id="welcome-banner",
                )
                yield Container(id="messages")

        with Container(id="input-area"):
            yield ChatInput(prompt=">>>")

        yield StatusBar(
            cwd=str(self.workspace_root),
            model=self._current_model,
            session_id=self._session_id,
            id="status-bar",
        )

    def on_mount(self) -> None:
        self.theme = self._theme_name
        self.title = "plaw-code"
        self.sub_title = f"Workspace: {self.workspace_root.name}"
        self.query_one("#input-area ChatInput", ChatInput).focus()

        # Populate model from provider
        try:
            model = str(getattr(self._app.provider, "model_name", ""))
            if model:
                self._current_model = model
                self.query_one("#status-bar", StatusBar).set_model(model)
        except Exception:
            pass

    # ── input submission ───────────────────────────────────────────────────

    async def on_chat_input_submitted(self, event: ChatInput.Submitted) -> None:
        user_input = event.value.strip()
        if not user_input:
            return

        chat_input = self.query_one("#input-area ChatInput", ChatInput)
        chat_input.clear()
        self._action_handler.record_submitted_line(user_input)

        if is_clear_command(user_input):
            self.action_clear()
            chat_input.focus()
            return

        status_bar = self.query_one("#status-bar", StatusBar)
        status_bar.set_processing(True)

        await self._mount_message(UserMessage(user_input))

        session_id = await self._process_input(user_input)

        status_bar.set_processing(False)

        if session_id and session_id != self._session_id:
            self._session_id = session_id
            status_bar.set_session(session_id)
            try:
                self.query_one("#welcome-banner", WelcomeBanner).set_session(session_id)
            except Exception:
                pass

        budget = self._app.get_current_budget()
        if budget is not None:
            status_bar.set_token_budget(budget)

        # Visual separator after each complete turn
        await self._mount_message(TurnSeparator())

        chat_input.focus()

    def on_chat_input_history_up(self, event: ChatInput.HistoryUp) -> None:
        chat_input = self.query_one("#input-area ChatInput", ChatInput)
        chat_input.value = self._action_handler.history_up(event.current)

    def on_chat_input_history_down(self, event: ChatInput.HistoryDown) -> None:
        chat_input = self.query_one("#input-area ChatInput", ChatInput)
        chat_input.value = self._action_handler.history_down()

    # ── message mounting callbacks ─────────────────────────────────────────

    async def _create_streaming_assistant(self, content: str) -> AssistantMessage:
        widget = AssistantMessage(content)
        await self._mount_message(widget)
        return widget

    async def _create_thinking(self, content: str) -> ThinkingMessage:
        widget = ThinkingMessage(content)
        await self._mount_message(widget)
        return widget

    async def _mount_message(self, widget) -> None:
        messages = self.query_one("#messages", Container)
        await messages.mount(widget)
        self.query_one("#chat", VerticalScroll).scroll_end(animate=False)

    async def _process_input(self, user_input: str) -> str | None:
        return await self._input_processor.process(
            user_input,
            self._session_id,
            self._mount_message,
            self._create_streaming_assistant,
            self._create_thinking,
            lambda msg: self._mount_message(SystemMessage(msg)),
            lambda msg: self._mount_message(ErrorMessage(msg)),
            lambda tool, args: self._mount_message(ToolCallMessage(tool, args)),
            lambda result: self._mount_message(ToolResultMessage(result)),
        )

    def _clear_messages_widget(self) -> None:
        try:
            self.query_one("#messages", Container).remove_children()
        except Exception:
            pass

    # ── actions ────────────────────────────────────────────────────────────

    def action_clear(self) -> None:
        self._clear_messages_widget()

    def action_cancel(self) -> None:
        cancelled = self._action_handler.cancel(self.exit)
        if cancelled:
            self.query_one("#status-bar", StatusBar).set_processing(False)

    def action_help(self) -> None:
        """F1: show help inline."""
        self._cmd_handler.handle_help(
            lambda msg: self.call_after_refresh(
                self._mount_message, SystemMessage(msg)
            )
        )

    def action_toggle_thinking(self) -> None:
        """Ctrl+T: click the last ThinkingMessage to expand/collapse."""
        try:
            widgets = list(self.query("#messages ThinkingMessage").results(ThinkingMessage))
            if widgets:
                widgets[-1].on_click()
        except Exception:
            pass


def run_tui(
    data_dir: Path,
    workspace_root: Path | None = None,
    permission_context: ToolPermissionContext | None = None,
    approval_adapter: ApprovalAdapter | None = None,
    session_id: str | None = None,
    theme: str = DEFAULT_THEME,
) -> None:
    """Run the Textual TUI."""
    app = ClaudeTUI(
        data_dir=data_dir,
        workspace_root=workspace_root,
        permission_context=permission_context,
        approval_adapter=approval_adapter,
        session_id=session_id,
        theme_name=theme,
    )
    app.run()


# Backward-compatible alias.
SimpleTUI = ClaudeTUI
