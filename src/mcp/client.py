"""MCP client implementation for connecting to MCP servers."""

from __future__ import annotations

import asyncio
import json
import subprocess
import threading
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable
from concurrent.futures import Future

from mcp.config import (
    ConnectedMCPServer,
    FailedMCPServer,
    MCPServerConfig,
    MCPServerState,
    PendingMCPServer,
    StdioTransport,
)


JSONRPC_REQUEST_ID = 0


def _next_id() -> str:
    global JSONRPC_REQUEST_ID
    JSONRPC_REQUEST_ID += 1
    return str(JSONRPC_REQUEST_ID)


@dataclass
class MCPClient:
    """Client for communicating with an MCP server via JSON-RPC over stdio."""

    config: MCPServerConfig
    _process: subprocess.Popen[bytes] | None = None
    _lock: threading.Lock = field(default_factory=threading.Lock)
    _pending_requests: dict[str, asyncio.Future[dict[str, Any]]] = field(
        default_factory=dict
    )
    _reader_thread: threading.Thread | None = None
    _stop_event: threading.Event = field(default_factory=threading.Event)

    def connect(self, timeout: float = 30.0) -> ConnectedMCPServer | FailedMCPServer:
        """Connect to the MCP server and verify connection."""
        if not isinstance(self.config.transport, StdioTransport):
            return FailedMCPServer(
                name=self.config.name,
                config=self.config,
                error="Only stdio transport supported in this implementation",
            )

        try:
            transport = self.config.transport
            self._process = subprocess.Popen(
                [transport.command] + transport.args,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env={**subprocess.os.environ, **transport.env}
                if transport.env
                else None,
            )

            initialize_response = self._send_request_sync(
                "initialize",
                {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {
                        "name": "python-plaw-code",
                        "version": "0.1.0",
                    },
                },
                timeout=timeout,
            )

            if "error" in initialize_response:
                self._cleanup()
                return FailedMCPServer(
                    name=self.config.name,
                    config=self.config,
                    error=initialize_response.get("error", {}).get(
                        "message", "Unknown error"
                    ),
                )

            self._send_notification("initialized", {})

            self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
            self._reader_thread.start()

            return ConnectedMCPServer(
                name=self.config.name,
                config=self.config,
                server_info=initialize_response.get("result", {}).get("serverInfo", {}),
                capabilities=initialize_response.get("result", {}).get(
                    "capabilities", {}
                ),
            )

        except subprocess.TimeoutExpired:
            self._cleanup()
            return FailedMCPServer(
                name=self.config.name,
                config=self.config,
                error="Connection timeout",
            )
        except Exception as exc:
            self._cleanup()
            return FailedMCPServer(
                name=self.config.name,
                config=self.config,
                error=str(exc),
            )

    def _send_request_sync(
        self,
        method: str,
        params: dict[str, Any],
        timeout: float,
    ) -> dict[str, Any]:
        """Send a JSON-RPC request synchronously and wait for response."""
        request_id = _next_id()
        request = {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": method,
            "params": params,
        }

        if self._process is None or self._process.stdin is None:
            return {"error": {"code": -1, "message": "Process not running"}}

        try:
            self._process.stdin.write(json.dumps(request).encode("utf-8") + b"\n")
            self._process.stdin.flush()

            import time

            start = time.monotonic()
            while time.monotonic() - start < timeout:
                if self._process.stdout is None:
                    break
                line = self._process.stdout.readline()
                if not line:
                    break
                try:
                    response = json.loads(line.decode("utf-8"))
                    if response.get("id") == request_id:
                        return response
                except json.JSONDecodeError:
                    continue
            return {"error": {"code": -2, "message": "Request timeout"}}
        except Exception as exc:
            return {"error": {"code": -3, "message": str(exc)}}

    def _send_notification(self, method: str, params: dict[str, Any]) -> None:
        """Send a JSON-RPC notification (no response expected)."""
        if self._process is None or self._process.stdin is None:
            return
        notification = {
            "jsonrpc": "2.0",
            "method": method,
            "params": params,
        }
        try:
            self._process.stdin.write(json.dumps(notification).encode("utf-8") + b"\n")
            self._process.stdin.flush()
        except Exception:
            pass

    def _read_loop(self) -> None:
        """Background thread to read responses from stdout."""
        while not self._stop_event.is_set():
            if self._process is None or self._process.stdout is None:
                break
            try:
                line = self._process.stdout.readline()
                if not line:
                    break
                try:
                    response = json.loads(line.decode("utf-8"))
                    if "id" in response:
                        req_id = response["id"]
                        with self._lock:
                            if req_id in self._pending_requests:
                                future = self._pending_requests.pop(req_id)
                                if response.get("error"):
                                    future.set_exception(
                                        Exception(
                                            response["error"].get(
                                                "message", "Unknown error"
                                            )
                                        )
                                    )
                                else:
                                    future.set_result(response)
                except json.JSONDecodeError:
                    continue
            except Exception:
                break

    async def list_prompts(self) -> list[dict[str, Any]]:
        """List all prompts available from this MCP server."""
        request_id = _next_id()
        request = {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": "prompts/list",
            "params": {},
        }

        if self._process is None or self._process.stdin is None:
            return []

        future: asyncio.Future[dict[str, Any]] = asyncio.Future()
        with self._lock:
            self._pending_requests[request_id] = future

        try:
            self._process.stdin.write(json.dumps(request).encode("utf-8") + b"\n")
            self._process.stdin.flush()
            response = await asyncio.wait_for(future, timeout=30.0)
            if "error" in response:
                return []
            return response.get("result", {}).get("prompts", [])
        except Exception:
            return []

    async def get_prompt(
        self,
        prompt_name: str,
        arguments: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """Get a prompt template with arguments filled in."""
        request_id = _next_id()
        request = {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": "prompts/get",
            "params": {
                "name": prompt_name,
                "arguments": arguments or {},
            },
        }

        if self._process is None or self._process.stdin is None:
            return {}

        future: asyncio.Future[dict[str, Any]] = asyncio.Future()
        with self._lock:
            self._pending_requests[request_id] = future

        try:
            self._process.stdin.write(json.dumps(request).encode("utf-8") + b"\n")
            self._process.stdin.flush()
            response = await asyncio.wait_for(future, timeout=30.0)
            if "error" in response:
                return {}
            return response.get("result", {})
        except Exception:
            return {}

    async def list_resources(self) -> list[dict[str, Any]]:
        """List all resources available from this MCP server."""
        request_id = _next_id()
        request = {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": "resources/list",
            "params": {},
        }

        if self._process is None or self._process.stdin is None:
            return []

        future: asyncio.Future[dict[str, Any]] = asyncio.Future()
        with self._lock:
            self._pending_requests[request_id] = future

        try:
            self._process.stdin.write(json.dumps(request).encode("utf-8") + b"\n")
            self._process.stdin.flush()
            response = await asyncio.wait_for(future, timeout=30.0)
            if "error" in response:
                return []
            return response.get("result", {}).get("resources", [])
        except Exception:
            return []

    async def read_resource(self, resource_uri: str) -> dict[str, Any]:
        """Read content from a resource."""
        request_id = _next_id()
        request = {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": "resources/read",
            "params": {"uri": resource_uri},
        }

        if self._process is None or self._process.stdin is None:
            return {}

        future: asyncio.Future[dict[str, Any]] = asyncio.Future()
        with self._lock:
            self._pending_requests[request_id] = future

        try:
            self._process.stdin.write(json.dumps(request).encode("utf-8") + b"\n")
            self._process.stdin.flush()
            response = await asyncio.wait_for(future, timeout=30.0)
            if "error" in response:
                return {}
            return response.get("result", {})
        except Exception:
            return {}

    async def list_tools(self) -> list[dict[str, Any]]:
        """List all tools available from this MCP server."""
        request_id = _next_id()
        request = {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": "tools/list",
            "params": {},
        }

        if self._process is None or self._process.stdin is None:
            return []

        future: asyncio.Future[dict[str, Any]] = asyncio.Future()
        with self._lock:
            self._pending_requests[request_id] = future

        try:
            self._process.stdin.write(json.dumps(request).encode("utf-8") + b"\n")
            self._process.stdin.flush()
            response = await asyncio.wait_for(future, timeout=30.0)
            if "error" in response:
                return []
            return response.get("result", {}).get("tools", [])
        except Exception:
            return []

    async def call_tool(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        timeout: float = 100.0,
    ) -> dict[str, Any]:
        """Call a tool on this MCP server."""
        request_id = _next_id()
        request = {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": arguments,
            },
        }

        if self._process is None or self._process.stdin is None:
            return {"error": {"code": -1, "message": "Process not running"}}

        future: asyncio.Future[dict[str, Any]] = asyncio.Future()
        with self._lock:
            self._pending_requests[request_id] = future

        try:
            self._process.stdin.write(json.dumps(request).encode("utf-8") + b"\n")
            self._process.stdin.flush()
            response = await asyncio.wait_for(future, timeout=timeout)
            if "error" in response:
                return response["error"]
            return response.get("result", {})
        except asyncio.TimeoutError:
            return {"error": {"code": -2, "message": "Tool call timeout"}}
        except Exception as exc:
            return {"error": {"code": -3, "message": str(exc)}}

    def disconnect(self) -> None:
        """Disconnect from the MCP server."""
        self._cleanup()
        if self._process:
            try:
                self._process.terminate()
                self._process.wait(timeout=5.0)
            except subprocess.TimeoutExpired:
                self._process.kill()
            self._process = None

    def _cleanup(self) -> None:
        """Clean up resources."""
        self._stop_event.set()
        if self._reader_thread and self._reader_thread.is_alive():
            self._reader_thread.join(timeout=2.0)


@dataclass
class MCPConnectionManager:
    """Manages multiple MCP server connections."""

    _clients: dict[str, MCPClient] = field(default_factory=dict)
    _connections: dict[str, ConnectedMCPServer | FailedMCPServer | PendingMCPServer] = (
        field(default_factory=dict)
    )

    def add_server(self, config: MCPServerConfig) -> MCPServerConnection:
        """Add and connect to an MCP server."""
        if config.disabled:
            from mcp.config import DisabledMCPServer

            return DisabledMCPServer(name=config.name, config=config)

        client = MCPClient(config=config)
        self._clients[config.name] = client

        pending = PendingMCPServer(name=config.name, config=config)
        self._connections[config.name] = pending

        result = client.connect()
        self._connections[config.name] = result
        return result

    def get_connection(self, name: str) -> ConnectedMCPServer | None:
        """Get a connected server by name."""
        conn = self._connections.get(name)
        if isinstance(conn, ConnectedMCPServer):
            return conn
        return None

    def get_client(self, name: str) -> MCPClient | None:
        """Get the client for a server."""
        return self._clients.get(name)

    def list_connections(
        self,
    ) -> dict[str, ConnectedMCPServer | FailedMCPServer | PendingMCPServer]:
        """List all server connections."""
        return dict(self._connections)

    def disconnect_all(self) -> None:
        """Disconnect all servers."""
        for client in self._clients.values():
            client.disconnect()
        self._clients.clear()
        self._connections.clear()
