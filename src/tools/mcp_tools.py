"""MCP resource and prompt tools."""

from __future__ import annotations

import asyncio
import json
from typing import Any

from pydantic import BaseModel, Field

from models.tools import ToolResult
from tools.base import BaseTool


def _run_async(coro: Any) -> Any:
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as pool:
                future = pool.submit(asyncio.run, coro)
                return future.result()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop.run_until_complete(coro)


# ------------------------------------------------------------------ #
# Input models                                                         #
# ------------------------------------------------------------------ #

class _EmptyInput(BaseModel):
    pass


class _GetPromptInput(BaseModel):
    prompt_name: str = Field(..., description="Name of the prompt")
    arguments: dict[str, str] = Field(
        default_factory=dict,
        description="Key-value arguments to fill into the prompt template",
    )


class _ReadResourceInput(BaseModel):
    resource_uri: str = Field(..., description="URI of the resource to read")


# ------------------------------------------------------------------ #
# Tools                                                                #
# ------------------------------------------------------------------ #

class ListMCPPromptsTool(BaseTool):
    """List prompt templates available from connected MCP servers."""

    name = "ListMCPPrompts"
    description = (
        "List all prompt templates available from connected MCP servers. "
        "Prompts are reusable templates with named arguments."
    )
    input_model = _EmptyInput
    concurrency_safe = True
    mutates_state = False

    def __init__(self, mcp_manager: Any) -> None:
        self._mcp_manager = mcp_manager

    def execute(self, tool_input: BaseModel) -> ToolResult:
        try:
            prompts = _run_async(self._mcp_manager.list_all_prompts())
        except Exception as exc:
            return ToolResult(
                tool_call_id="", name=self.name, content=str(exc), is_error=True
            )

        if not prompts:
            return ToolResult(
                tool_call_id="", name=self.name, content="No MCP prompts available."
            )

        lines = ["Available MCP Prompts:"]
        for p in prompts:
            args = p.get("arguments") or []
            arg_names = [a.get("name", "") for a in args if isinstance(a, dict)]
            arg_str = f" ({', '.join(arg_names)})" if arg_names else ""
            lines.append(
                f"  {p.get('name', '?')}{arg_str}  [server: {p.get('server', '?')}]"
            )
            if p.get("description"):
                lines.append(f"    {p['description']}")
        return ToolResult(tool_call_id="", name=self.name, content="\n".join(lines))


class GetMCPPromptTool(BaseTool):
    """Retrieve a filled prompt template from an MCP server."""

    name = "GetMCPPrompt"
    description = (
        "Retrieve a prompt template from an MCP server with arguments filled in. "
        "Use ListMCPPrompts to discover available prompts."
    )
    input_model = _GetPromptInput
    concurrency_safe = True
    mutates_state = False

    def __init__(self, mcp_manager: Any) -> None:
        self._mcp_manager = mcp_manager

    def execute(self, tool_input: BaseModel) -> ToolResult:
        assert isinstance(tool_input, _GetPromptInput)
        try:
            result = _run_async(
                self._mcp_manager.get_prompt(
                    tool_input.prompt_name, tool_input.arguments or None
                )
            )
        except Exception as exc:
            return ToolResult(
                tool_call_id="", name=self.name, content=str(exc), is_error=True
            )

        if not result:
            return ToolResult(
                tool_call_id="",
                name=self.name,
                content=f"Prompt not found: {tool_input.prompt_name}",
                is_error=True,
            )

        messages = result.get("messages", [])
        if not messages:
            return ToolResult(
                tool_call_id="", name=self.name, content=json.dumps(result, indent=2)
            )

        parts: list[str] = []
        for msg in messages:
            role = msg.get("role", "unknown")
            content = msg.get("content", {})
            text = content.get("text", "") if isinstance(content, dict) else str(content)
            parts.append(f"{role}: {text}")
        return ToolResult(tool_call_id="", name=self.name, content="\n\n".join(parts))


class ListMCPResourcesTool(BaseTool):
    """List data resources available from connected MCP servers."""

    name = "ListMCPResources"
    description = (
        "List all data resources (files, APIs, databases) available from "
        "connected MCP servers."
    )
    input_model = _EmptyInput
    concurrency_safe = True
    mutates_state = False

    def __init__(self, mcp_manager: Any) -> None:
        self._mcp_manager = mcp_manager

    def execute(self, tool_input: BaseModel) -> ToolResult:
        try:
            resources = _run_async(self._mcp_manager.list_all_resources())
        except Exception as exc:
            return ToolResult(
                tool_call_id="", name=self.name, content=str(exc), is_error=True
            )

        if not resources:
            return ToolResult(
                tool_call_id="", name=self.name, content="No MCP resources available."
            )

        lines = ["Available MCP Resources:"]
        for r in resources:
            lines.append(
                f"  {r.get('name', r.get('uri', '?'))}  uri={r.get('uri', '?')}  "
                f"[server: {r.get('server', '?')}]"
            )
            if r.get("description"):
                lines.append(f"    {r['description']}")
        return ToolResult(tool_call_id="", name=self.name, content="\n".join(lines))


class ReadMCPResourceTool(BaseTool):
    """Read content from an MCP resource by URI."""

    name = "ReadMCPResource"
    description = (
        "Read content from an MCP resource. "
        "Use ListMCPResources to discover available URIs."
    )
    input_model = _ReadResourceInput
    concurrency_safe = True
    mutates_state = False

    def __init__(self, mcp_manager: Any) -> None:
        self._mcp_manager = mcp_manager

    def execute(self, tool_input: BaseModel) -> ToolResult:
        assert isinstance(tool_input, _ReadResourceInput)
        try:
            result = _run_async(self._mcp_manager.read_resource(tool_input.resource_uri))
        except Exception as exc:
            return ToolResult(
                tool_call_id="", name=self.name, content=str(exc), is_error=True
            )

        if not result:
            return ToolResult(
                tool_call_id="",
                name=self.name,
                content=f"Resource not found: {tool_input.resource_uri}",
                is_error=True,
            )

        contents = result.get("contents", [])
        if not contents:
            return ToolResult(tool_call_id="", name=self.name, content="[Empty resource]")

        parts: list[str] = []
        for item in contents:
            if isinstance(item, dict):
                if "text" in item:
                    parts.append(item["text"])
                elif "blob" in item:
                    parts.append(f"[Binary data: {len(item['blob'])} bytes]")
            else:
                parts.append(str(item))
        return ToolResult(tool_call_id="", name=self.name, content="\n".join(parts))
