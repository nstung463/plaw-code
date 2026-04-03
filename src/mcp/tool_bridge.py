"""Bridge for exposing MCP tools as internal tools."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, create_model

from mcp.client import MCPClient
from mcp.config import ConnectedMCPServer
from models.tools import ToolResult
from tools.base import BaseTool


def build_mcp_tool_name(server_name: str, tool_name: str) -> str:
    """Build fully-qualified MCP tool name: mcp__serverName__toolName."""
    return f"mcp__{server_name}__{tool_name}"


def parse_mcp_tool_name(full_name: str) -> tuple[str, str] | None:
    """Parse MCP tool name into (server_name, tool_name)."""
    if not full_name.startswith("mcp__"):
        return None
    parts = full_name[5:].split("__", 1)
    if len(parts) != 2:
        return None
    return (parts[0], parts[1])


class MCPToolInput(BaseModel):
    """Dynamic input model for MCP tools."""

    class Config:
        extra = "allow"


class MCPTool(BaseTool):
    """Tool wrapper for an MCP tool."""

    name: str
    description: str
    input_model: type[BaseModel] = MCPToolInput
    concurrency_safe: bool = True
    mutates_state: bool = False

    _server_name: str
    _tool_name: str
    _client: MCPClient

    def __init__(
        self,
        server_name: str,
        tool_name: str,
        description: str,
        input_schema: dict[str, Any] | None = None,
        client: MCPClient | None = None,
    ) -> None:
        super().__init__()
        self._server_name = server_name
        self._tool_name = tool_name
        self.name = build_mcp_tool_name(server_name, tool_name)
        self.description = description or f"MCP tool: {tool_name}"
        self._client = client

        if input_schema and "properties" in input_schema:
            self.input_model = self._create_input_model(input_schema)

    def _create_input_model(self, schema: dict[str, Any]) -> type[BaseModel]:
        """Create a Pydantic model from JSON Schema."""
        properties = schema.get("properties", {})
        required = schema.get("required", [])

        field_definitions: dict[str, Any] = {}
        for prop_name, prop_def in properties.items():
            prop_type: type = str
            if prop_def.get("type") == "integer":
                prop_type = int
            elif prop_def.get("type") == "number":
                prop_type = float
            elif prop_def.get("type") == "boolean":
                prop_type = bool
            elif prop_def.get("type") == "array":
                prop_type = list
            elif prop_def.get("type") == "object":
                prop_type = dict

            default = ... if prop_name in required else None
            field_definitions[prop_name] = (prop_type, default)

        return create_model(
            f"MCPToolInput_{self._server_name}_{self._tool_name}",
            **field_definitions,
        )

    def execute(self, tool_input: BaseModel) -> ToolResult:
        """Execute the MCP tool via the client."""
        if self._client is None:
            return ToolResult(
                tool_call_id="",
                name=self.name,
                content="MCP client not available",
                is_error=True,
            )

        import asyncio

        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

        try:
            result = loop.run_until_complete(
                self._client.call_tool(self._tool_name, tool_input.model_dump())
            )
            if "error" in result:
                return ToolResult(
                    tool_call_id="",
                    name=self.name,
                    content=result["error"].get("message", "Tool call failed"),
                    is_error=True,
                )

            content = self._format_result(result)
            return ToolResult(
                tool_call_id="",
                name=self.name,
                content=content,
                is_error=False,
            )
        except Exception as exc:
            return ToolResult(
                tool_call_id="",
                name=self.name,
                content=str(exc),
                is_error=True,
            )

    def _format_result(self, result: dict[str, Any]) -> str:
        """Format tool result content."""
        content = result.get("content", [])
        if isinstance(content, list):
            parts = []
            for item in content:
                if isinstance(item, dict):
                    if item.get("type") == "text":
                        parts.append(item.get("text", ""))
                    elif item.get("type") == "image":
                        parts.append(f"[Image: {item.get('data', '...')}]")
                    elif item.get("type") == "resource":
                        parts.append(f"[Resource: {item.get('uri', '...')}]")
                else:
                    parts.append(str(item))
            return "\n".join(parts)
        return str(content)


class MCPToolBridge:
    """Bridge for fetching and exposing MCP tools."""

    def __init__(self, client: MCPClient) -> None:
        self._client = client

    async def fetch_tools(self) -> list[MCPTool]:
        """Fetch all tools from the MCP server."""
        raw_tools = await self._client.list_tools()
        tools: list[MCPTool] = []

        for raw_tool in raw_tools:
            tool_name = raw_tool.get("name", "")
            description = raw_tool.get("description", "")
            input_schema = raw_tool.get("inputSchema")

            if isinstance(input_schema, str):
                import json

                try:
                    input_schema = json.loads(input_schema)
                except json.JSONDecodeError:
                    input_schema = None

            if tool_name:
                tools.append(
                    MCPTool(
                        server_name=self._client.config.name,
                        tool_name=tool_name,
                        description=description,
                        input_schema=input_schema,
                        client=self._client,
                    )
                )

        return tools

    def fetch_tools_sync(self) -> list[MCPTool]:
        """Synchronously fetch tools (blocking)."""
        import asyncio

        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        return loop.run_until_complete(self.fetch_tools())
