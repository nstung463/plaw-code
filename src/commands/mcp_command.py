"""MCP server management command."""

from __future__ import annotations

from typing import Any, Callable

from commands.models import Command


def handle_mcp(
    args: str, context: dict[str, Any], on_done: Callable[[str | None], None]
) -> None:
    parts = args.strip().split(maxsplit=1)
    subcommand = parts[0].lower() if parts else "list"
    target = parts[1].strip() if len(parts) > 1 else None

    mcp_manager = context.get("mcp_manager")

    if subcommand in ("list", ""):
        if mcp_manager is None:
            on_done("No MCP servers configured.")
            return
        connections = mcp_manager.list_connections()
        if not connections:
            on_done("No MCP servers configured.")
            return
        lines = ["MCP Servers:", ""]
        for name, state in connections.items():
            status = type(state).__name__.replace("MCPServer", "")
            lines.append(f"  {name:20s}  {status}")
        on_done("\n".join(lines))
        return

    if subcommand == "reconnect":
        if mcp_manager is None:
            on_done("No MCP manager available.")
            return
        if not target:
            on_done("Usage: /mcp reconnect <server-name>")
            return
        client = mcp_manager.get_client(target)
        if client is None:
            on_done(f"Server not found: {target}")
            return
        client.disconnect()
        result = mcp_manager.add_server(client.config)
        on_done(f"Reconnected {target}: {type(result).__name__}")
        return

    if subcommand in ("enable", "disable"):
        on_done(
            f"enable/disable not persisted in this session. "
            f"Edit your MCP config file to {subcommand} '{target or 'server'}'."
        )
        return

    on_done(f"Unknown subcommand: {subcommand}\nUsage: /mcp [list|reconnect] [name]")


COMMAND = Command(
    name="mcp",
    description="Manage MCP servers: /mcp [list|reconnect] [name]",
    handler=handle_mcp,
)
