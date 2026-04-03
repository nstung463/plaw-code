"""Tests for Phase 3 — MCP resource/prompt extensions on MCPClient."""

from __future__ import annotations

import asyncio
import json
from unittest.mock import MagicMock, patch

import pytest

from mcp.client import MCPClient
from mcp.config import MCPServerConfig, StdioTransport


def _make_client() -> MCPClient:
    cfg = MCPServerConfig(
        name="test", transport=StdioTransport(command="echo", args=[])
    )
    return MCPClient(config=cfg)


def _fake_process(responses: list[dict]) -> MagicMock:
    """Return a mock Popen that yields the given JSON-RPC responses."""
    import io

    lines = [json.dumps(r).encode() + b"\n" for r in responses]
    proc = MagicMock()
    proc.stdin = MagicMock()
    proc.stdout = io.BytesIO(b"".join(lines))
    proc.stderr = io.BytesIO(b"")
    return proc


class TestMCPClientPrompts:
    @pytest.mark.asyncio
    async def test_list_prompts_returns_empty_when_no_process(self):
        client = _make_client()
        result = await client.list_prompts()
        assert result == []

    @pytest.mark.asyncio
    async def test_list_prompts_returns_list(self):
        client = _make_client()
        prompts_data = [{"name": "code-gen", "description": "Generate code"}]

        async def _mock_send(*_args, **_kwargs):
            return {"result": {"prompts": prompts_data}}

        with patch.object(client, "_send_request_async", _mock_send, create=True):
            # Simulate a future-based response
            client._process = MagicMock()
            client._process.stdin = MagicMock()

            future: asyncio.Future[dict] = asyncio.get_event_loop().create_future()
            future.set_result({"result": {"prompts": prompts_data}})

            with patch.object(
                asyncio, "wait_for", return_value={"result": {"prompts": prompts_data}}
            ):
                with patch.dict(client._pending_requests, {}):
                    # Patch stdin write to be a no-op and pre-populate future
                    client._process.stdin.write = MagicMock()
                    client._process.stdin.flush = MagicMock()

                    orig_wait_for = asyncio.wait_for

                    async def fake_wait_for(fut, timeout):  # type: ignore
                        return {"result": {"prompts": prompts_data}}

                    with patch("asyncio.wait_for", fake_wait_for):
                        result = await client.list_prompts()

        assert result == prompts_data

    @pytest.mark.asyncio
    async def test_get_prompt_returns_empty_when_no_process(self):
        client = _make_client()
        result = await client.get_prompt("code-gen")
        assert result == {}

    @pytest.mark.asyncio
    async def test_get_prompt_with_arguments(self):
        client = _make_client()
        client._process = MagicMock()
        client._process.stdin = MagicMock()
        client._process.stdin.write = MagicMock()
        client._process.stdin.flush = MagicMock()

        messages = [{"role": "user", "content": {"text": "Write Python code"}}]

        async def fake_wait_for(fut, timeout):  # type: ignore
            return {"result": {"messages": messages}}

        with patch("asyncio.wait_for", fake_wait_for):
            result = await client.get_prompt("code-gen", {"language": "Python"})

        assert result == {"messages": messages}


class TestMCPClientResources:
    @pytest.mark.asyncio
    async def test_list_resources_returns_empty_when_no_process(self):
        client = _make_client()
        result = await client.list_resources()
        assert result == []

    @pytest.mark.asyncio
    async def test_read_resource_returns_empty_when_no_process(self):
        client = _make_client()
        result = await client.read_resource("file:///data.json")
        assert result == {}

    @pytest.mark.asyncio
    async def test_list_resources_returns_list(self):
        client = _make_client()
        client._process = MagicMock()
        client._process.stdin = MagicMock()
        client._process.stdin.write = MagicMock()
        client._process.stdin.flush = MagicMock()

        resources_data = [{"uri": "file:///data.json", "name": "Data"}]

        async def fake_wait_for(fut, timeout):  # type: ignore
            return {"result": {"resources": resources_data}}

        with patch("asyncio.wait_for", fake_wait_for):
            result = await client.list_resources()

        assert result == resources_data

    @pytest.mark.asyncio
    async def test_read_resource_returns_content(self):
        client = _make_client()
        client._process = MagicMock()
        client._process.stdin = MagicMock()
        client._process.stdin.write = MagicMock()
        client._process.stdin.flush = MagicMock()

        content_data = {"contents": [{"text": "hello world"}]}

        async def fake_wait_for(fut, timeout):  # type: ignore
            return {"result": content_data}

        with patch("asyncio.wait_for", fake_wait_for):
            result = await client.read_resource("file:///data.json")

        assert result == content_data
