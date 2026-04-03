"""Tests for Phase 3 — MCPManager."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from mcp.config import (
    ConnectedMCPServer,
    DisabledMCPServer,
    FailedMCPServer,
    MCPServerConfig,
    PendingMCPServer,
    StdioTransport,
)
from mcp.manager import MCPManager


def _cfg(name: str, disabled: bool = False) -> MCPServerConfig:
    return MCPServerConfig(
        name=name,
        transport=StdioTransport(command="echo", args=[]),
        disabled=disabled,
    )


def _connected(cfg: MCPServerConfig) -> ConnectedMCPServer:
    return ConnectedMCPServer(name=cfg.name, config=cfg, server_info={}, capabilities={})


def _failed(cfg: MCPServerConfig) -> FailedMCPServer:
    return FailedMCPServer(name=cfg.name, config=cfg, error="connection refused")


class TestMCPManagerAddRemove:
    def test_add_disabled_server(self):
        mgr = MCPManager()
        cfg = _cfg("disabled-srv", disabled=True)
        result = mgr.add_server(cfg)
        assert isinstance(result, DisabledMCPServer)
        assert "disabled-srv" in mgr.list_connections()

    def test_add_server_stores_client(self):
        mgr = MCPManager()
        cfg = _cfg("srv1")
        with patch("mcp.manager.MCPClient") as MockClient:
            mock_instance = MagicMock()
            mock_instance.connect.return_value = _connected(cfg)
            MockClient.return_value = mock_instance
            mgr.add_server(cfg)
        assert "srv1" in mgr._clients

    def test_remove_server_disconnects(self):
        mgr = MCPManager()
        cfg = _cfg("srv1")
        mock_client = MagicMock()
        mgr._clients["srv1"] = mock_client
        mgr._connections["srv1"] = _connected(cfg)

        mgr.remove_server("srv1")

        mock_client.disconnect.assert_called_once()
        assert "srv1" not in mgr._clients
        assert "srv1" not in mgr._connections

    def test_disconnect_all(self):
        mgr = MCPManager()
        cfg1 = _cfg("a")
        cfg2 = _cfg("b")
        c1, c2 = MagicMock(), MagicMock()
        mgr._clients = {"a": c1, "b": c2}
        mgr._connections = {"a": _connected(cfg1), "b": _connected(cfg2)}

        mgr.disconnect_all()

        c1.disconnect.assert_called_once()
        c2.disconnect.assert_called_once()
        assert not mgr._clients
        assert not mgr._connections

    def test_list_connections(self):
        mgr = MCPManager()
        cfg = _cfg("srv1")
        mgr._connections["srv1"] = _connected(cfg)
        conns = mgr.list_connections()
        assert "srv1" in conns

    def test_get_client(self):
        mgr = MCPManager()
        mock_client = MagicMock()
        mgr._clients["srv1"] = mock_client
        assert mgr.get_client("srv1") is mock_client
        assert mgr.get_client("missing") is None


class TestMCPManagerPrompts:
    @pytest.mark.asyncio
    async def test_list_all_prompts_aggregates_servers(self):
        mgr = MCPManager()
        cfg = _cfg("srv1")
        mock_client = AsyncMock()
        mock_client.list_prompts = AsyncMock(
            return_value=[{"name": "tmpl1", "description": "A template"}]
        )
        mgr._clients["srv1"] = mock_client
        mgr._connections["srv1"] = _connected(cfg)

        prompts = await mgr.list_all_prompts()

        assert len(prompts) == 1
        assert prompts[0]["name"] == "tmpl1"
        assert prompts[0]["server"] == "srv1"

    @pytest.mark.asyncio
    async def test_list_all_prompts_skips_disconnected(self):
        mgr = MCPManager()
        cfg = _cfg("srv1")
        mock_client = AsyncMock()
        mock_client.list_prompts = AsyncMock(return_value=[{"name": "x"}])
        mgr._clients["srv1"] = mock_client
        # Server is not connected (FailedMCPServer)
        mgr._connections["srv1"] = _failed(cfg)

        prompts = await mgr.list_all_prompts()
        assert prompts == []

    @pytest.mark.asyncio
    async def test_get_prompt_routes_to_correct_server(self):
        mgr = MCPManager()
        cfg = _cfg("srv1")
        mock_client = AsyncMock()
        mock_client.list_prompts = AsyncMock(return_value=[{"name": "gen"}])
        mock_client.get_prompt = AsyncMock(
            return_value={"messages": [{"role": "user", "content": {"text": "hi"}}]}
        )
        mgr._clients["srv1"] = mock_client
        mgr._connections["srv1"] = _connected(cfg)

        result = await mgr.get_prompt("gen", {"lang": "Python"})

        mock_client.get_prompt.assert_called_once_with("gen", {"lang": "Python"})
        assert "messages" in result

    @pytest.mark.asyncio
    async def test_get_prompt_returns_empty_when_not_found(self):
        mgr = MCPManager()
        cfg = _cfg("srv1")
        mock_client = AsyncMock()
        mock_client.list_prompts = AsyncMock(return_value=[])
        mgr._clients["srv1"] = mock_client
        mgr._connections["srv1"] = _connected(cfg)

        result = await mgr.get_prompt("nonexistent")
        assert result == {}


class TestMCPManagerResources:
    @pytest.mark.asyncio
    async def test_list_all_resources_aggregates_servers(self):
        mgr = MCPManager()
        cfg = _cfg("srv1")
        mock_client = AsyncMock()
        mock_client.list_resources = AsyncMock(
            return_value=[{"uri": "file:///a.json", "name": "A"}]
        )
        mgr._clients["srv1"] = mock_client
        mgr._connections["srv1"] = _connected(cfg)

        resources = await mgr.list_all_resources()

        assert len(resources) == 1
        assert resources[0]["uri"] == "file:///a.json"
        assert resources[0]["server"] == "srv1"

    @pytest.mark.asyncio
    async def test_read_resource_routes_correctly(self):
        mgr = MCPManager()
        cfg = _cfg("srv1")
        uri = "file:///data.json"
        mock_client = AsyncMock()
        mock_client.list_resources = AsyncMock(return_value=[{"uri": uri, "name": "D"}])
        mock_client.read_resource = AsyncMock(
            return_value={"contents": [{"text": "hello"}]}
        )
        mgr._clients["srv1"] = mock_client
        mgr._connections["srv1"] = _connected(cfg)

        result = await mgr.read_resource(uri)

        mock_client.read_resource.assert_called_once_with(uri)
        assert result["contents"][0]["text"] == "hello"

    @pytest.mark.asyncio
    async def test_read_resource_returns_empty_when_not_found(self):
        mgr = MCPManager()
        cfg = _cfg("srv1")
        mock_client = AsyncMock()
        mock_client.list_resources = AsyncMock(return_value=[])
        mgr._clients["srv1"] = mock_client
        mgr._connections["srv1"] = _connected(cfg)

        result = await mgr.read_resource("file:///missing.json")
        assert result == {}
