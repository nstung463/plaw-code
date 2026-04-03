from __future__ import annotations

from pathlib import Path

from core.app import PlawCodeApp
from models.messages import Message
from permissions.models import ToolPermissionContext
from providers.base import ProviderError
from testing_support import ScriptedProvider, ScriptedChatModel
from langchain_core.messages import AIMessage


def test_process_input_routes_help_command(tmp_path: Path) -> None:
    app = PlawCodeApp(tmp_path)

    session_id, messages, handled_as_command = app.process_input("/help")

    assert handled_as_command is True
    assert session_id
    assert len(messages) == 1
    assert messages[0].role == "system"
    assert "Available commands:" in messages[0].content


def test_process_input_resume_returns_existing_transcript(tmp_path: Path) -> None:
    app = PlawCodeApp(tmp_path)
    app.history.append("session-1", Message(role="user", content="hello"))
    app.history.append("session-1", Message(role="assistant", content="world"))

    session_id, messages, handled_as_command = app.process_input("/resume session-1")

    assert handled_as_command is True
    assert session_id == "session-1"
    assert len(messages) == 1
    assert "user: hello" in messages[0].content
    assert "assistant: world" in messages[0].content


def test_process_input_model_command_updates_runtime_state(tmp_path: Path) -> None:
    app = PlawCodeApp(tmp_path)

    _session_id, messages, handled_as_command = app.process_input("/model claude-opus-4")

    assert handled_as_command is True
    assert app.current_model == "claude-opus-4"
    assert "Model set to claude-opus-4" in messages[0].content


def test_process_input_permissions_command_updates_context(tmp_path: Path) -> None:
    context = ToolPermissionContext()
    app = PlawCodeApp(tmp_path, permission_context=context)

    _session_id, messages, handled_as_command = app.process_input(
        "/permissions allow shell_command"
    )

    assert handled_as_command is True
    assert "Added always-allow rule" in messages[0].content
    assert context.always_allow_rules["userSettings"] == ["shell_command"]


def test_process_input_permissions_ask_command_updates_context(tmp_path: Path) -> None:
    context = ToolPermissionContext()
    app = PlawCodeApp(tmp_path, permission_context=context)

    _session_id, messages, handled_as_command = app.process_input(
        "/permissions ask Bash(npm publish:*)"
    )

    assert handled_as_command is True
    assert "Added always-ask rule" in messages[0].content
    assert context.always_ask_rules["userSettings"] == ["Bash(npm publish:*)"]


def test_permissions_persist_between_app_instances(tmp_path: Path) -> None:
    app = PlawCodeApp(tmp_path)

    _session_id, _messages, handled_as_command = app.process_input(
        "/permissions allow shell_command"
    )
    assert handled_as_command is True

    reloaded = PlawCodeApp(tmp_path)
    assert reloaded.permission_context.always_allow_rules["userSettings"] == [
        "shell_command"
    ]


def test_process_input_non_command_uses_prompt_flow(tmp_path: Path) -> None:
    model = ScriptedChatModel(responses=[AIMessage(content="done")], seen_messages=[])
    app = PlawCodeApp(tmp_path, provider=ScriptedProvider(model))

    session_id, messages, handled_as_command = app.process_input("hello")

    assert handled_as_command is False
    assert session_id
    assert [message.role for message in messages] == ["user", "assistant"]
    assert messages[-1].content == "done"


def test_process_input_surfaces_provider_error_message(tmp_path: Path) -> None:
    model = ScriptedChatModel(
        responses=[AIMessage(content="unused")],
        failures={0: ProviderError("Connection error.")},
        seen_messages=[],
    )
    app = PlawCodeApp(tmp_path, provider=ScriptedProvider(model))

    _session_id, messages, handled_as_command = app.process_input("who are you")

    assert handled_as_command is False
    assert [message.role for message in messages] == ["user", "system"]
    assert messages[-1].content == "Provider error: Connection error."
