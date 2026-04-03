"""Tests for Phase 2 — Rich Markdown rendering in AssistantMessage."""

from __future__ import annotations

import pytest
from textual.widget import Widget
from textual.widgets import Markdown, Static

from tui.widgets.messages import (
    AppMessage,
    AssistantMessage,
    ErrorMessage,
    MessageBase,
    SystemMessage,
    ToolCallMessage,
    ToolResultMessage,
    UserMessage,
)


class TestAssistantMessage:
    def test_is_widget_not_static(self):
        msg = AssistantMessage("hello")
        assert isinstance(msg, Widget)
        assert not isinstance(msg, Static)

    def test_stores_content(self):
        msg = AssistantMessage("# Heading\n**bold**")
        assert msg._content == "# Heading\n**bold**"

    def test_compose_yields_markdown(self):
        msg = AssistantMessage("test content")
        children = list(msg.compose())
        assert len(children) == 1
        assert isinstance(children[0], Markdown)

    def test_compose_markdown_has_content(self):
        content = "**bold** and `code`"
        msg = AssistantMessage(content)
        children = list(msg.compose())
        markdown_widget = children[0]
        assert isinstance(markdown_widget, Markdown)

    def test_empty_content(self):
        msg = AssistantMessage("")
        children = list(msg.compose())
        assert isinstance(children[0], Markdown)

    def test_kwargs_forwarded(self):
        msg = AssistantMessage("hi", id="test-id")
        assert msg.id == "test-id"


class TestOtherMessageTypesStillStatic:
    """Simple message types must be Widget subclasses; some are now composed."""

    def test_user_message_is_static(self):
        assert isinstance(UserMessage("hi"), Static)

    def test_error_message_is_static(self):
        assert isinstance(ErrorMessage("err"), Static)

    def test_system_message_is_static(self):
        assert isinstance(SystemMessage("sys"), Static)

    def test_app_message_is_static(self):
        assert isinstance(AppMessage("app"), Static)

    def test_tool_call_message_is_widget(self):
        # ToolCallMessage is now a composed Widget (header + args rows)
        assert isinstance(ToolCallMessage("tool", "arg=1"), Widget)

    def test_tool_result_message_is_widget(self):
        # ToolResultMessage is now a composed Widget (header + expandable body)
        assert isinstance(ToolResultMessage("result"), Widget)

    def test_message_base_is_static(self):
        assert issubclass(MessageBase, Static)
