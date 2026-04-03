"""Tests for new TUI widgets introduced in the UX improvement pass."""

from __future__ import annotations

import pytest
from textual.widget import Widget
from textual.widgets import Markdown, Static, TextArea

from tui.widgets.messages import (
    AssistantMessage,
    CompactBoundaryMessage,
    ThinkingMessage,
    ToolCallMessage,
    ToolResultMessage,
    TurnSeparator,
    UserMessage,
)
from tui.widgets.chat_input import ChatInput
from tui.widgets.welcome_banner import WelcomeBanner
from tui.widgets.status_bar import StatusBar, _SPINNER
from tui.slash_registry import (
    ALL_AUTOCOMPLETE_STRINGS,
    resolve_line,
    format_help_commands_block,
    COMMANDS,
)


# ─── AssistantMessage ─────────────────────────────────────────────────────────

class TestAssistantMessage:
    def test_is_widget(self):
        assert isinstance(AssistantMessage("hi"), Widget)

    def test_stores_content(self):
        m = AssistantMessage("**bold**")
        assert m._content == "**bold**"

    def test_compose_yields_markdown(self):
        children = list(AssistantMessage("test").compose())
        assert len(children) == 1
        assert isinstance(children[0], Markdown)

    def test_empty_content(self):
        children = list(AssistantMessage("").compose())
        assert isinstance(children[0], Markdown)

    def test_stream_chunk_updates_content(self):
        m = AssistantMessage("start")
        m._content = "start"
        # simulate no DOM — stream_chunk should not raise
        m.stream_chunk("start updated")
        assert m._content == "start updated"
        assert m._streaming is True

    def test_finalize_clears_streaming(self):
        m = AssistantMessage("")
        m._streaming = True
        m.finalize("final text")
        assert m._content == "final text"
        assert m._streaming is False

    def test_update_content(self):
        m = AssistantMessage("old")
        m.update_content("new content")
        assert m._content == "new content"


# ─── ThinkingMessage ──────────────────────────────────────────────────────────

class TestThinkingMessage:
    def test_is_widget(self):
        assert isinstance(ThinkingMessage(), Widget)

    def test_default_not_expanded(self):
        m = ThinkingMessage("some thought")
        assert m._expanded is False

    def test_stores_content(self):
        m = ThinkingMessage("deep thought")
        assert m._content == "deep thought"

    def test_compose_yields_two_statics(self):
        children = list(ThinkingMessage("x").compose())
        assert len(children) == 2
        assert all(isinstance(c, Static) for c in children)

    def test_set_content_updates_field(self):
        m = ThinkingMessage()
        m.set_content("new thought")
        assert m._content == "new thought"

    def test_on_click_toggles_expanded(self):
        m = ThinkingMessage("thought")
        assert not m._expanded
        m.on_click()
        assert m._expanded
        m.on_click()
        assert not m._expanded


# ─── CompactBoundaryMessage ───────────────────────────────────────────────────

class TestCompactBoundaryMessage:
    def test_is_static(self):
        assert isinstance(CompactBoundaryMessage(), Static)

    def test_contains_compact_text(self):
        m = CompactBoundaryMessage()
        # Static stores content in name-mangled _Static__content
        rendered = str(m._Static__content)
        assert "compacted" in rendered.lower() or "✻" in rendered


# ─── TurnSeparator ───────────────────────────────────────────────────────────

class TestTurnSeparator:
    def test_is_static(self):
        assert isinstance(TurnSeparator(), Static)

    def test_renders_horizontal_line(self):
        m = TurnSeparator()
        rendered = str(m._Static__content)
        assert "─" in rendered


# ─── ToolCallMessage ─────────────────────────────────────────────────────────

class TestToolCallMessage:
    def test_is_widget(self):
        assert isinstance(ToolCallMessage("BashTool", 'cmd="ls"'), Widget)

    def test_stores_name(self):
        m = ToolCallMessage("BashTool", 'cmd="ls"')
        assert m._tool_name == "BashTool"

    def test_stores_args(self):
        m = ToolCallMessage("BashTool", 'cmd="ls"')
        assert m._args == 'cmd="ls"'

    def test_compose_header_contains_name(self):
        m = ToolCallMessage("ReadFile", "path='/tmp/x'")
        children = list(m.compose())
        header = children[0]
        assert isinstance(header, Static)
        assert "ReadFile" in str(header._Static__content)

    def test_compose_no_args_single_child(self):
        m = ToolCallMessage("NoArgTool", "")
        children = list(m.compose())
        # Only header when no args
        assert len(children) == 1

    def test_compose_with_args_two_children(self):
        m = ToolCallMessage("BashTool", "cmd='ls'")
        children = list(m.compose())
        assert len(children) == 2

    def test_emoji_in_header(self):
        m = ToolCallMessage("BashTool", "")
        children = list(m.compose())
        header_text = str(children[0]._Static__content)
        assert "⚙" in header_text


# ─── ToolResultMessage ────────────────────────────────────────────────────────

class TestToolResultMessage:
    def test_is_widget(self):
        assert isinstance(ToolResultMessage("result"), Widget)

    def test_stores_full_content(self):
        m = ToolResultMessage("hello world")
        assert m._full_content == "hello world"

    def test_default_not_expanded(self):
        m = ToolResultMessage("x")
        assert m._expanded is False

    def test_compose_two_children(self):
        m = ToolResultMessage("content")
        children = list(m.compose())
        assert len(children) == 2

    def test_short_content_no_expand_hint(self):
        short = "a" * 10
        m = ToolResultMessage(short)
        children = list(m.compose())
        header_text = str(children[0]._Static__content)
        # No "click to expand" hint for short content
        assert "expand" not in header_text.lower()

    def test_long_content_shows_expand_hint(self):
        long = "x" * 400
        m = ToolResultMessage(long)
        children = list(m.compose())
        header_text = str(children[0]._Static__content)
        assert "expand" in header_text.lower()

    def test_long_content_body_is_truncated(self):
        long = "x" * 400
        m = ToolResultMessage(long)
        children = list(m.compose())
        body_text = str(children[1]._Static__content)
        assert len(body_text) < len(long)

    def test_on_click_toggles_expanded(self):
        m = ToolResultMessage("x" * 400)
        assert not m._expanded
        m.on_click()
        assert m._expanded
        m.on_click()
        assert not m._expanded

    def test_on_click_short_content_noop(self):
        m = ToolResultMessage("short")
        m.on_click()
        assert not m._expanded  # no change for short content


# ─── ChatInput ───────────────────────────────────────────────────────────────

class TestChatInput:
    def test_is_widget(self):
        assert isinstance(ChatInput(), Widget)

    def test_compose_has_textarea(self):
        # ChatInput uses TextArea internally — verify via source inspection
        import inspect
        ci = ChatInput()
        src = inspect.getsource(ci.compose)
        assert "TextArea" in src

    def test_compose_has_hint_static(self):
        # ChatInput yields a hint Static with id="input-hint"
        import inspect
        ci = ChatInput()
        src = inspect.getsource(ci.compose)
        assert "input-hint" in src

    def test_submitted_message_has_value(self):
        msg = ChatInput.Submitted("hello")
        assert msg.value == "hello"

    def test_history_up_message_has_current(self):
        msg = ChatInput.HistoryUp("current text")
        assert msg.current == "current text"

    def test_history_down_message_exists(self):
        msg = ChatInput.HistoryDown()
        assert msg is not None

    def test_complete_slash_message_has_partial(self):
        msg = ChatInput.CompleteSlash("/hel")
        assert msg.partial == "/hel"


# ─── WelcomeBanner ────────────────────────────────────────────────────────────

class TestWelcomeBanner:
    def test_is_static(self):
        assert isinstance(WelcomeBanner(), Static)

    def test_stores_session_and_model(self):
        b = WelcomeBanner(session_id="abc", model="claude-3")
        assert b._session_id == "abc"
        assert b._model == "claude-3"

    def test_set_session_updates_field(self):
        b = WelcomeBanner()
        b.set_session("new-session-id")
        assert b._session_id == "new-session-id"

    def test_set_model_updates_field(self):
        b = WelcomeBanner()
        b.set_model("gpt-4")
        assert b._model == "gpt-4"


# ─── StatusBar ───────────────────────────────────────────────────────────────

class TestStatusBarSpinner:
    def test_spinner_frames_non_empty(self):
        assert len(_SPINNER) > 0
        assert all(len(f) == 1 for f in _SPINNER)

    def test_not_processing_by_default(self):
        bar = StatusBar()
        assert bar._processing is False

    def test_set_processing_true(self):
        bar = StatusBar()
        bar._processing = True
        assert bar._processing

    def test_set_model(self):
        bar = StatusBar()
        bar._model = "claude-sonnet"
        assert bar._model == "claude-sonnet"

    def test_truncate_exact_length(self):
        assert StatusBar._truncate("abc", 3) == "abc"

    def test_truncate_over_length(self):
        result = StatusBar._truncate("abcdefghij", 5)
        assert len(result) <= 5
        assert result.endswith("…")

    def test_truncate_under_length(self):
        assert StatusBar._truncate("ab", 10) == "ab"

    def test_cost_pricing_lookup(self):
        from tui.widgets.status_bar import _get_pricing
        in_p, out_p = _get_pricing("claude-sonnet-4-6")
        assert in_p > 0
        assert out_p > 0

    def test_cost_pricing_default_for_unknown(self):
        from tui.widgets.status_bar import _get_pricing, _DEFAULT_PRICING
        assert _get_pricing("unknown-model") == _DEFAULT_PRICING


# ─── slash_registry new commands ────────────────────────────────────────────

class TestSlashRegistryNewCommands:
    def _names(self):
        return {cmd.name for cmd in COMMANDS}

    def test_context_registered(self):
        assert "/context" in self._names()

    def test_summary_registered(self):
        assert "/summary" in self._names()

    def test_session_registered(self):
        assert "/session" in self._names()

    def test_resolve_context(self):
        assert resolve_line("/context") == "/context"

    def test_resolve_summary(self):
        assert resolve_line("/summary") == "/summary"

    def test_resolve_session(self):
        assert resolve_line("/session list") == "/session"

    def test_autocomplete_includes_new_commands(self):
        assert "/context" in ALL_AUTOCOMPLETE_STRINGS
        assert "/summary" in ALL_AUTOCOMPLETE_STRINGS
        assert "/session" in ALL_AUTOCOMPLETE_STRINGS

    def test_help_block_includes_new_commands(self):
        block = format_help_commands_block()
        assert "/context" in block
        assert "/summary" in block
        assert "/session" in block
