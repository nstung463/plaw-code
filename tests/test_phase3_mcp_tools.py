"""Tests for Phase 3 — MCP resource/prompt tools and AskUserQuestion."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from tools.ask_user_question import AskUserQuestionTool, _AskInput
from tools.mcp_tools import (
    GetMCPPromptTool,
    ListMCPPromptsTool,
    ListMCPResourcesTool,
    ReadMCPResourceTool,
    _EmptyInput,
    _GetPromptInput,
    _ReadResourceInput,
)


# ------------------------------------------------------------------ #
# Helpers                                                              #
# ------------------------------------------------------------------ #

def _make_manager(
    prompts: list | None = None,
    resources: list | None = None,
    prompt_result: dict | None = None,
    resource_result: dict | None = None,
) -> MagicMock:
    mgr = MagicMock()

    async def _list_prompts():
        return prompts or []

    async def _get_prompt(name, args=None):
        return prompt_result or {}

    async def _list_resources():
        return resources or []

    async def _read_resource(uri):
        return resource_result or {}

    mgr.list_all_prompts = _list_prompts
    mgr.get_prompt = _get_prompt
    mgr.list_all_resources = _list_resources
    mgr.read_resource = _read_resource
    return mgr


# ------------------------------------------------------------------ #
# ListMCPPromptsTool                                                   #
# ------------------------------------------------------------------ #

class TestListMCPPromptsTool:
    def test_no_prompts_returns_message(self):
        tool = ListMCPPromptsTool(_make_manager(prompts=[]))
        result = tool.execute(_EmptyInput())
        assert not result.is_error
        assert "No MCP prompts" in result.content

    def test_lists_prompts(self):
        mgr = _make_manager(
            prompts=[
                {
                    "name": "tmpl",
                    "description": "A template",
                    "server": "srv1",
                    "arguments": [{"name": "lang"}],
                }
            ]
        )
        tool = ListMCPPromptsTool(mgr)
        result = tool.execute(_EmptyInput())
        assert not result.is_error
        assert "tmpl" in result.content
        assert "lang" in result.content
        assert "srv1" in result.content

    def test_exception_returns_error(self):
        mgr = MagicMock()

        async def _raise():
            raise RuntimeError("connection lost")

        mgr.list_all_prompts = _raise
        tool = ListMCPPromptsTool(mgr)
        result = tool.execute(_EmptyInput())
        assert result.is_error
        assert "connection lost" in result.content


# ------------------------------------------------------------------ #
# GetMCPPromptTool                                                     #
# ------------------------------------------------------------------ #

class TestGetMCPPromptTool:
    def test_prompt_not_found(self):
        tool = GetMCPPromptTool(_make_manager(prompt_result={}))
        inp = _GetPromptInput(prompt_name="missing")
        result = tool.execute(inp)
        assert result.is_error
        assert "not found" in result.content

    def test_returns_prompt_messages(self):
        mgr = _make_manager(
            prompt_result={
                "messages": [
                    {"role": "user", "content": {"text": "Write Python code"}},
                ]
            }
        )
        tool = GetMCPPromptTool(mgr)
        inp = _GetPromptInput(prompt_name="code-gen", arguments={"lang": "Python"})
        result = tool.execute(inp)
        assert not result.is_error
        assert "user" in result.content
        assert "Write Python code" in result.content

    def test_returns_raw_json_when_no_messages(self):
        mgr = _make_manager(prompt_result={"description": "just a description"})
        tool = GetMCPPromptTool(mgr)
        inp = _GetPromptInput(prompt_name="code-gen")
        result = tool.execute(inp)
        assert not result.is_error
        assert "description" in result.content


# ------------------------------------------------------------------ #
# ListMCPResourcesTool                                                 #
# ------------------------------------------------------------------ #

class TestListMCPResourcesTool:
    def test_no_resources_returns_message(self):
        tool = ListMCPResourcesTool(_make_manager(resources=[]))
        result = tool.execute(_EmptyInput())
        assert not result.is_error
        assert "No MCP resources" in result.content

    def test_lists_resources(self):
        mgr = _make_manager(
            resources=[
                {
                    "uri": "file:///data.json",
                    "name": "Data",
                    "description": "Sample data",
                    "server": "srv1",
                }
            ]
        )
        tool = ListMCPResourcesTool(mgr)
        result = tool.execute(_EmptyInput())
        assert not result.is_error
        assert "file:///data.json" in result.content
        assert "Data" in result.content
        assert "srv1" in result.content


# ------------------------------------------------------------------ #
# ReadMCPResourceTool                                                  #
# ------------------------------------------------------------------ #

class TestReadMCPResourceTool:
    def test_resource_not_found(self):
        tool = ReadMCPResourceTool(_make_manager(resource_result={}))
        inp = _ReadResourceInput(resource_uri="file:///missing.json")
        result = tool.execute(inp)
        assert result.is_error
        assert "not found" in result.content

    def test_returns_text_content(self):
        mgr = _make_manager(
            resource_result={"contents": [{"text": "hello world"}]}
        )
        tool = ReadMCPResourceTool(mgr)
        inp = _ReadResourceInput(resource_uri="file:///data.json")
        result = tool.execute(inp)
        assert not result.is_error
        assert "hello world" in result.content

    def test_returns_empty_resource_message(self):
        mgr = _make_manager(resource_result={"contents": []})
        tool = ReadMCPResourceTool(mgr)
        inp = _ReadResourceInput(resource_uri="file:///empty.json")
        result = tool.execute(inp)
        assert not result.is_error
        assert "Empty resource" in result.content

    def test_handles_binary_content(self):
        mgr = _make_manager(
            resource_result={"contents": [{"blob": "abc123", "mimeType": "image/png"}]}
        )
        tool = ReadMCPResourceTool(mgr)
        inp = _ReadResourceInput(resource_uri="file:///image.png")
        result = tool.execute(inp)
        assert not result.is_error
        assert "Binary data" in result.content


# ------------------------------------------------------------------ #
# AskUserQuestionTool                                                  #
# ------------------------------------------------------------------ #

class TestAskUserQuestionTool:
    def test_returns_user_response(self):
        tool = AskUserQuestionTool(input_callback=lambda _: "Yes, proceed")
        inp = _AskInput(question="Should I delete this file?")
        result = tool.execute(inp)
        assert not result.is_error
        assert result.content == "Yes, proceed"

    def test_uses_default_when_empty(self):
        tool = AskUserQuestionTool(input_callback=lambda _: "")
        inp = _AskInput(question="Enter filename:", default="output.txt")
        result = tool.execute(inp)
        assert not result.is_error
        assert result.content == "output.txt"

    def test_returns_user_input_over_default(self):
        tool = AskUserQuestionTool(input_callback=lambda _: "myfile.py")
        inp = _AskInput(question="Enter filename:", default="output.txt")
        result = tool.execute(inp)
        assert result.content == "myfile.py"

    def test_handles_eof_gracefully(self):
        def raise_eof(_: str) -> str:
            raise EOFError

        tool = AskUserQuestionTool(input_callback=raise_eof)
        inp = _AskInput(question="Any question?", default="fallback")
        result = tool.execute(inp)
        assert not result.is_error
        assert result.content == "fallback"

    def test_no_default_eof_returns_empty(self):
        def raise_eof(_: str) -> str:
            raise EOFError

        tool = AskUserQuestionTool(input_callback=raise_eof)
        inp = _AskInput(question="Any question?")
        result = tool.execute(inp)
        assert not result.is_error
        assert result.content == ""

    def test_prompt_includes_default_hint(self):
        captured: list[str] = []

        def capture(prompt: str) -> str:
            captured.append(prompt)
            return ""

        tool = AskUserQuestionTool(input_callback=capture)
        inp = _AskInput(question="Choose?", default="yes")
        tool.execute(inp)
        assert captured
        assert "default: yes" in captured[0]
