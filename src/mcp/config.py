"""MCP configuration and server state types."""

from __future__ import annotations

from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field


class TransportType(str, Enum):
    STDIO = "stdio"
    SSE = "sse"
    HTTP = "http"
    WS = "ws"
    SDK = "sdk"
    CLAUDEAI_PROXY = "claudeai-proxy"
    SSE_IDE = "sse-ide"
    WS_IDE = "ws-ide"


class MCPServerState(str, Enum):
    PENDING = "pending"
    CONNECTED = "connected"
    FAILED = "failed"
    NEEDS_AUTH = "needs-auth"
    DISABLED = "disabled"


class StdioTransport(BaseModel):
    type: Literal[TransportType.STDIO] = TransportType.STDIO
    command: str
    args: list[str] = Field(default_factory=list)
    env: dict[str, str] = Field(default_factory=dict)


class SSELransport(BaseModel):
    type: Literal[TransportType.SSE] = TransportType.SSE
    url: str
    headers: dict[str, str] = Field(default_factory=dict)
    headers_helper: str | None = None
    oauth: dict[str, Any] | None = None


class HTTPTransport(BaseModel):
    type: Literal[TransportType.HTTP] = TransportType.HTTP
    url: str
    headers: dict[str, str] = Field(default_factory=dict)
    headers_helper: str | None = None
    oauth: dict[str, Any] | None = None


class WSTransport(BaseModel):
    type: Literal[TransportType.WS] = TransportType.WS
    url: str
    headers: dict[str, str] = Field(default_factory=dict)


class SDKTransport(BaseModel):
    type: Literal[TransportType.SDK] = TransportType.SDK
    name: str


class ClaudeAIProxyTransport(BaseModel):
    type: Literal[TransportType.CLAUDEAI_PROXY] = TransportType.CLAUDEAI_PROXY
    url: str
    id: str


class SSEIDELransport(BaseModel):
    type: Literal[TransportType.SSE_IDE] = TransportType.SSE_IDE
    url: str
    ide_name: str


class WSIDELransport(BaseModel):
    type: Literal[TransportType.WS_IDE] = TransportType.WS_IDE
    url: str
    ide_name: str
    auth_token: str | None = None


MCPServerTransport = (
    StdioTransport
    | SSELransport
    | HTTPTransport
    | WSTransport
    | SDKTransport
    | ClaudeAIProxyTransport
    | SSEIDELransport
    | WSIDELransport
)


class MCPServerConfig(BaseModel):
    name: str
    transport: MCPServerTransport
    disabled: bool = False
    allow_list: list[str] = Field(default_factory=list)
    deny_list: list[str] = Field(default_factory=list)


class ConnectedMCPServer(BaseModel):
    state: Literal[MCPServerState.CONNECTED] = MCPServerState.CONNECTED
    name: str
    config: MCPServerConfig
    server_info: dict[str, Any] = Field(default_factory=dict)
    capabilities: dict[str, Any] = Field(default_factory=dict)


class FailedMCPServer(BaseModel):
    state: Literal[MCPServerState.FAILED] = MCPServerState.FAILED
    name: str
    config: MCPServerConfig
    error: str | None = None


class NeedsAuthMCPServer(BaseModel):
    state: Literal[MCPServerState.NEEDS_AUTH] = MCPServerState.NEEDS_AUTH
    name: str
    config: MCPServerConfig


class DisabledMCPServer(BaseModel):
    state: Literal[MCPServerState.DISABLED] = MCPServerState.DISABLED
    name: str
    config: MCPServerConfig


class PendingMCPServer(BaseModel):
    state: Literal[MCPServerState.PENDING] = MCPServerState.PENDING
    name: str
    config: MCPServerConfig
    reconnect_attempt: int = 0
    max_reconnect_attempts: int = 5


MCPServerConnection = (
    ConnectedMCPServer
    | FailedMCPServer
    | NeedsAuthMCPServer
    | DisabledMCPServer
    | PendingMCPServer
)


class MCPConfig(BaseModel):
    servers: list[MCPServerConfig] = Field(default_factory=list)


def load_mcp_config_from_file(path: str | None = None) -> MCPConfig:
    """Load MCP configuration from .mcp.json file."""
    import json
    from pathlib import Path

    if path is None:
        path = ".mcp.json"

    file_path = Path(path)
    if not file_path.exists():
        return MCPConfig()

    try:
        data = json.loads(file_path.read_text())
        configs: list[MCPServerConfig] = []
        for name, server_data in data.get("servers", {}).items():
            transport_data = server_data.get("transport", {})
            transport_type = transport_data.get("type", "stdio")

            if transport_type == "stdio":
                transport = StdioTransport(
                    command=transport_data["command"],
                    args=transport_data.get("args", []),
                    env=transport_data.get("env", {}),
                )
            elif transport_type == "sse":
                transport = SSELransport(
                    url=transport_data["url"],
                    headers=transport_data.get("headers", {}),
                    headers_helper=transport_data.get("headersHelper"),
                    oauth=transport_data.get("oauth"),
                )
            elif transport_type == "http":
                transport = HTTPTransport(
                    url=transport_data["url"],
                    headers=transport_data.get("headers", {}),
                    headers_helper=transport_data.get("headersHelper"),
                    oauth=transport_data.get("oauth"),
                )
            elif transport_type == "ws":
                transport = WSTransport(
                    url=transport_data["url"],
                    headers=transport_data.get("headers", {}),
                )
            elif transport_type == "sdk":
                transport = SDKTransport(
                    name=transport_data["name"],
                )
            elif transport_type == "claudeai-proxy":
                transport = ClaudeAIProxyTransport(
                    url=transport_data["url"],
                    id=transport_data["id"],
                )
            else:
                continue

            configs.append(
                MCPServerConfig(
                    name=name,
                    transport=transport,
                    disabled=server_data.get("disabled", False),
                    allow_list=server_data.get("allowList", []),
                    deny_list=server_data.get("denyList", []),
                )
            )
        return MCPConfig(servers=configs)
    except (json.JSONDecodeError, KeyError, TypeError):
        return MCPConfig()
