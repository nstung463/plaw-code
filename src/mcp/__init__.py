"""MCP (Model Context Protocol) module."""

from __future__ import annotations

from mcp.client import MCPClient, MCPConnectionManager
from mcp.manager import MCPManager
from mcp.config import (
    ConnectedMCPServer,
    DisabledMCPServer,
    FailedMCPServer,
    MCPServerConfig,
    MCPServerState,
    MCPConfig,
    MCPServerConnection,
    NeedsAuthMCPServer,
    PendingMCPServer,
    StdioTransport,
    load_mcp_config_from_file,
)
from mcp.tool_bridge import (
    MCPTool,
    MCPToolBridge,
    build_mcp_tool_name,
    parse_mcp_tool_name,
)

__all__ = [
    "MCPClient",
    "MCPConnectionManager",
    "MCPManager",
    "MCPConfig",
    "MCPServerConfig",
    "MCPServerConnection",
    "MCPServerState",
    "ConnectedMCPServer",
    "DisabledMCPServer",
    "FailedMCPServer",
    "NeedsAuthMCPServer",
    "PendingMCPServer",
    "StdioTransport",
    "MCPTool",
    "MCPToolBridge",
    "build_mcp_tool_name",
    "parse_mcp_tool_name",
    "load_mcp_config_from_file",
]
