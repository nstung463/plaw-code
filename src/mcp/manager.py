"""MCPManager: orchestrates multiple MCP server connections."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from typing import Any

from mcp.client import MCPClient
from mcp.config import (
    ConnectedMCPServer,
    FailedMCPServer,
    MCPServerConfig,
    PendingMCPServer,
)
from mcp.tool_bridge import MCPTool, MCPToolBridge, build_mcp_tool_name

logger = logging.getLogger(__name__)

MCPServerConnection = ConnectedMCPServer | FailedMCPServer | PendingMCPServer


@dataclass
class MCPManager:
    """Manages multiple MCP server connections with resource/prompt support."""

    _clients: dict[str, MCPClient] = field(default_factory=dict)
    _connections: dict[str, Any] = field(default_factory=dict)

    # ------------------------------------------------------------------ #
    # Connection management                                                #
    # ------------------------------------------------------------------ #

    def add_server(self, config: MCPServerConfig) -> Any:
        """Add and connect to an MCP server."""
        if config.disabled:
            from mcp.config import DisabledMCPServer
            result = DisabledMCPServer(name=config.name, config=config)
            self._connections[config.name] = result
            return result

        client = MCPClient(config=config)
        self._clients[config.name] = client
        self._connections[config.name] = PendingMCPServer(name=config.name, config=config)

        result = client.connect()
        self._connections[config.name] = result
        if isinstance(result, FailedMCPServer):
            logger.warning("Failed to connect to MCP server %s: %s", config.name, result.error)
        else:
            logger.info("Connected to MCP server: %s", config.name)
        return result

    def remove_server(self, name: str) -> None:
        """Disconnect and remove a server."""
        client = self._clients.pop(name, None)
        if client is not None:
            client.disconnect()
        self._connections.pop(name, None)

    def reload_server(self, name: str) -> Any:
        """Disconnect and reconnect a server."""
        conn = self._connections.get(name)
        if conn is None:
            return None
        config = conn.config
        self.remove_server(name)
        return self.add_server(config)

    def get_client(self, name: str) -> MCPClient | None:
        return self._clients.get(name)

    def get_connection(self, name: str) -> Any:
        return self._connections.get(name)

    def list_connections(self) -> dict[str, Any]:
        return dict(self._connections)

    def disconnect_all(self) -> None:
        for client in self._clients.values():
            client.disconnect()
        self._clients.clear()
        self._connections.clear()

    # ------------------------------------------------------------------ #
    # Tool aggregation                                                     #
    # ------------------------------------------------------------------ #

    def get_all_tools_sync(self) -> list[MCPTool]:
        """Synchronously fetch tools from all connected servers."""
        tools: list[MCPTool] = []
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        for name, client in self._clients.items():
            if isinstance(self._connections.get(name), ConnectedMCPServer):
                try:
                    bridge = MCPToolBridge(client)
                    server_tools = loop.run_until_complete(bridge.fetch_tools())
                    tools.extend(server_tools)
                except Exception as exc:
                    logger.warning("Error fetching tools from %s: %s", name, exc)
        return tools

    async def get_all_tools(self) -> list[MCPTool]:
        """Async fetch tools from all connected servers."""
        tools: list[MCPTool] = []
        for name, client in self._clients.items():
            if isinstance(self._connections.get(name), ConnectedMCPServer):
                try:
                    bridge = MCPToolBridge(client)
                    server_tools = await bridge.fetch_tools()
                    tools.extend(server_tools)
                except Exception as exc:
                    logger.warning("Error fetching tools from %s: %s", name, exc)
        return tools

    # ------------------------------------------------------------------ #
    # Prompts                                                              #
    # ------------------------------------------------------------------ #

    async def list_all_prompts(self) -> list[dict[str, Any]]:
        """List prompts from all connected servers, adding 'server' key."""
        result: list[dict[str, Any]] = []
        for name, client in self._clients.items():
            if not isinstance(self._connections.get(name), ConnectedMCPServer):
                continue
            try:
                prompts = await client.list_prompts()
                for p in prompts:
                    result.append({**p, "server": name})
            except Exception as exc:
                logger.warning("Error listing prompts from %s: %s", name, exc)
        return result

    async def get_prompt(
        self,
        prompt_name: str,
        arguments: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """Get a prompt from whichever server provides it."""
        for name, client in self._clients.items():
            if not isinstance(self._connections.get(name), ConnectedMCPServer):
                continue
            try:
                prompts = await client.list_prompts()
                if any(p.get("name") == prompt_name for p in prompts):
                    return await client.get_prompt(prompt_name, arguments)
            except Exception as exc:
                logger.warning("Error getting prompt %s from %s: %s", prompt_name, name, exc)
        return {}

    # ------------------------------------------------------------------ #
    # Resources                                                            #
    # ------------------------------------------------------------------ #

    async def list_all_resources(self) -> list[dict[str, Any]]:
        """List resources from all connected servers, adding 'server' key."""
        result: list[dict[str, Any]] = []
        for name, client in self._clients.items():
            if not isinstance(self._connections.get(name), ConnectedMCPServer):
                continue
            try:
                resources = await client.list_resources()
                for r in resources:
                    result.append({**r, "server": name})
            except Exception as exc:
                logger.warning("Error listing resources from %s: %s", name, exc)
        return result

    async def read_resource(self, resource_uri: str) -> dict[str, Any]:
        """Read a resource from whichever server provides it."""
        for name, client in self._clients.items():
            if not isinstance(self._connections.get(name), ConnectedMCPServer):
                continue
            try:
                resources = await client.list_resources()
                if any(r.get("uri") == resource_uri for r in resources):
                    return await client.read_resource(resource_uri)
            except Exception as exc:
                logger.warning("Error reading resource %s from %s: %s", resource_uri, name, exc)
        return {}
