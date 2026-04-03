"""Tests for plaw.memory."""

import pytest
from plaw.memory import Memory


def test_empty_memory_has_no_messages():
    mem = Memory()
    assert len(mem) == 0
    assert mem.messages == []


def test_system_prompt_is_first_message():
    mem = Memory(system_prompt="Be helpful.")
    assert len(mem) == 1
    assert mem.messages[0] == {"role": "system", "content": "Be helpful."}


def test_add_user_message():
    mem = Memory()
    mem.add_user("Hello!")
    assert mem.messages[-1] == {"role": "user", "content": "Hello!"}


def test_add_assistant_message():
    mem = Memory()
    mem.add_assistant("Hi there!")
    assert mem.messages[-1] == {"role": "assistant", "content": "Hi there!"}


def test_add_tool_result():
    mem = Memory()
    mem.add_tool_result("call_abc123", "file contents here")
    msg = mem.messages[-1]
    assert msg["role"] == "tool"
    assert msg["tool_call_id"] == "call_abc123"
    assert msg["content"] == "file contents here"


def test_clear_preserves_system_prompt():
    mem = Memory(system_prompt="You are helpful.")
    mem.add_user("Hi")
    mem.add_assistant("Hello!")
    mem.clear(keep_system=True)
    assert len(mem) == 1
    assert mem.messages[0]["role"] == "system"


def test_clear_removes_system_prompt_when_requested():
    mem = Memory(system_prompt="You are helpful.")
    mem.add_user("Hi")
    mem.clear(keep_system=False)
    assert len(mem) == 0


def test_message_order_is_preserved():
    mem = Memory()
    mem.add_user("first")
    mem.add_assistant("second")
    mem.add_user("third")
    roles = [m["role"] for m in mem.messages]
    assert roles == ["user", "assistant", "user"]


def test_add_assistant_tool_calls_stores_raw_object():
    """add_assistant_tool_calls should store whatever object is passed."""
    mem = Memory()
    fake_msg = object()
    mem.add_assistant_tool_calls(fake_msg)
    assert mem.messages[-1] is fake_msg


def test_dict_messages_excludes_raw_objects():
    """dict_messages should only return proper dict messages."""
    mem = Memory(system_prompt="Sys")
    mem.add_user("Hi")
    fake_msg = object()
    mem.add_assistant_tool_calls(fake_msg)
    mem.add_tool_result("call_1", "result")
    # All 4 messages are in .messages
    assert len(mem.messages) == 4
    # But only the 3 dicts appear in dict_messages
    assert len(mem.dict_messages) == 3
    roles = [m["role"] for m in mem.dict_messages]
    assert roles == ["system", "user", "tool"]
