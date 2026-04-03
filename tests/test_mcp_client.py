"""Tests for MCP client and configuration."""

import pytest

from mcp.config import (
    MCPServerConfig,
    StdioTransport,
    MCPConfig,
    MCPServerState,
    ConnectedMCPServer,
    FailedMCPServer,
    PendingMCPServer,
    DisabledMCPServer,
    load_mcp_config_from_file,
)
from mcp.client import MCPClient, MCPConnectionManager
from mcp.tool_bridge import build_mcp_tool_name, parse_mcp_tool_name, MCPTool


class TestMCPToolName:
    def test_build_mcp_tool_name(self) -> None:
        assert build_mcp_tool_name("filesystem", "read") == "mcp__filesystem__read"
        assert (
            build_mcp_tool_name("github", "create_issue") == "mcp__github__create_issue"
        )

    def test_parse_mcp_tool_name_valid(self) -> None:
        assert parse_mcp_tool_name("mcp__filesystem__read") == ("filesystem", "read")
        assert parse_mcp_tool_name("mcp__github__create_issue") == (
            "github",
            "create_issue",
        )

    def test_parse_mcp_tool_name_invalid(self) -> None:
        assert parse_mcp_tool_name("read") is None
        assert parse_mcp_tool_name("mcp__read") is None
        assert parse_mcp_tool_name("tool__read") is None


class TestMCPServerConfig:
    def test_stdio_transport(self) -> None:
        transport = StdioTransport(
            command="npx",
            args=["-y", "@modelcontextprotocol/server-filesystem", "/tmp"],
            env={"DEBUG": "1"},
        )
        assert transport.command == "npx"
        assert transport.args == [
            "-y",
            "@modelcontextprotocol/server-filesystem",
            "/tmp",
        ]
        assert transport.env == {"DEBUG": "1"}

    def test_server_config(self) -> None:
        transport = StdioTransport(command="npx", args=["server"])
        config = MCPServerConfig(
            name="test-server",
            transport=transport,
            disabled=False,
        )
        assert config.name == "test-server"
        assert isinstance(config.transport, StdioTransport)


class TestMCPConnectionManager:
    def test_manager_starts_empty(self) -> None:
        manager = MCPConnectionManager()
        assert manager.list_connections() == {}
        assert manager.get_connection("test") is None

    def test_disabled_server(self) -> None:
        manager = MCPConnectionManager()
        transport = StdioTransport(command="npx", args=["server"])
        config = MCPServerConfig(
            name="disabled-server", transport=transport, disabled=True
        )

        result = manager.add_server(config)

        assert isinstance(result, DisabledMCPServer)
        assert result.name == "disabled-server"
        assert manager.get_connection("disabled-server") is None


class TestMCPTool:
    def test_tool_name_format(self) -> None:
        tool = MCPTool(
            server_name="github",
            tool_name="create_issue",
            description="Create a GitHub issue",
        )
        assert tool.name == "mcp__github__create_issue"

    def test_tool_default_input_model(self) -> None:
        tool = MCPTool(
            server_name="test",
            tool_name="do_something",
            description="Does something",
        )
        assert tool.input_model is not None


class TestMCPConfigLoading:
    def test_load_config_from_nonexistent_file(self) -> None:
        config = load_mcp_config_from_file("/nonexistent/path/.mcp.json")
        assert config.servers == []

    def test_load_config_invalid_json(self, tmp_path: pytest.TempPathFactory) -> None:
        config_file = tmp_path / ".mcp.json"
        config_file.write_text("not valid json")

        config = load_mcp_config_from_file(str(config_file))
        assert config.servers == []

    def test_load_config_valid(self, tmp_path: pytest.TempPathFactory) -> None:
        config_file = tmp_path / ".mcp.json"
        config_file.write_text(
            """{
            "servers": {
                "test-server": {
                    "transport": {
                        "type": "stdio",
                        "command": "npx",
                        "args": ["-y", "server"]
                    }
                }
            }
        }"""
        )

        config = load_mcp_config_from_file(str(config_file))
        assert len(config.servers) == 1
        assert config.servers[0].name == "test-server"
        assert isinstance(config.servers[0].transport, StdioTransport)
