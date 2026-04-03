# Phase 3: MCP & Polish (Weeks 5-6)

**Timeline:** 2 weeks  
**Goal:** Complete MCP feature set and session management  
**Team:** 2 engineers + 0.5 QA  
**Dependencies:** Phase 1 & 2 complete

---

## Overview

Phase 3 completes the v1.0 feature set by:
1. Implementing MCP resource handling (prompts, templates)
2. Adding multi-server connection pooling
3. Building interactive tools (AskUserQuestion)
4. Completing session metadata system
5. Adding final essential commands (/context, /summary)

After Phase 3, plaw-code Python will be production-ready at ~40% feature parity with TypeScript but delivering ~80% of user value.

---

## Deliverable 1: MCP Resource Handling

### Problem Statement

Current MCP implementation only handles tools. TypeScript also supports:
- **Prompts:** Reusable prompt templates provided by MCP servers
- **Resources:** Static or dynamic data (files, API responses)

These are part of the MCP spec and many servers expose them.

### Solution Design

**MCP Resource Types:**
```
Tools      → Already implemented (Phase 1)
Prompts    → Template prompts with arguments
Resources  → Static/dynamic data sources
```

**Architecture:**
```
┌────────────────────────────────────┐
│      MCPClient (existing)          │
│  - connect()                       │
│  - list_tools()      ✅            │
│  - list_prompts()    ← NEW         │
│  - list_resources()  ← NEW         │
│  - read_resource()   ← NEW         │
│  - get_prompt()      ← NEW         │
└────────────────────────────────────┘
```

**Implementation:**

**Update `src/mcp/client.py`:**

```python
from mcp import ClientSession
from mcp.types import (
    Tool,
    Prompt,
    Resource,
    GetPromptResult,
    ReadResourceResult,
)


class MCPClient:
    """Enhanced MCP client with resource support."""
    
    def __init__(self, server_config: MCPServerConfig):
        self.config = server_config
        self.session: Optional[ClientSession] = None
        self.tools: dict[str, Tool] = {}
        self.prompts: dict[str, Prompt] = {}
        self.resources: dict[str, Resource] = {}
    
    async def connect(self):
        """Connect to MCP server and discover capabilities."""
        # Existing connection logic...
        
        # Discover prompts
        try:
            prompts_result = await self.session.list_prompts()
            self.prompts = {
                prompt.name: prompt
                for prompt in prompts_result.prompts
            }
        except Exception as e:
            logger.warning(f"Server does not support prompts: {e}")
        
        # Discover resources
        try:
            resources_result = await self.session.list_resources()
            self.resources = {
                resource.uri: resource
                for resource in resources_result.resources
            }
        except Exception as e:
            logger.warning(f"Server does not support resources: {e}")
    
    async def get_prompt(
        self,
        prompt_name: str,
        arguments: Optional[dict] = None,
    ) -> GetPromptResult:
        """Get a prompt template with arguments filled in."""
        if prompt_name not in self.prompts:
            raise ValueError(f"Unknown prompt: {prompt_name}")
        
        result = await self.session.get_prompt(
            name=prompt_name,
            arguments=arguments or {},
        )
        return result
    
    async def read_resource(
        self,
        resource_uri: str,
    ) -> ReadResourceResult:
        """Read content from a resource."""
        if resource_uri not in self.resources:
            raise ValueError(f"Unknown resource: {resource_uri}")
        
        result = await self.session.read_resource(uri=resource_uri)
        return result
    
    async def list_prompts(self) -> list[Prompt]:
        """List available prompts."""
        return list(self.prompts.values())
    
    async def list_resources(self) -> list[Resource]:
        """List available resources."""
        return list(self.resources.values())


# New resource-related tools
class ListMCPResourcesTool(BaseTool):
    """List resources available from MCP servers."""
    
    name = "ListMCPResources"
    description = """
    List all resources available from connected MCP servers.
    
    Resources are data sources (files, APIs, databases) exposed by MCP servers.
    
    Returns:
        List of resources with URI, name, and description.
    """
    
    def __init__(self, mcp_manager: MCPManager):
        super().__init__()
        self.mcp_manager = mcp_manager
    
    async def _arun(self) -> str:
        """List resources from all servers."""
        all_resources = []
        
        for server_name, client in self.mcp_manager.clients.items():
            resources = await client.list_resources()
            for resource in resources:
                all_resources.append({
                    "server": server_name,
                    "uri": resource.uri,
                    "name": resource.name,
                    "description": resource.description,
                })
        
        if not all_resources:
            return "No MCP resources available."
        
        # Format as table
        output = ["**Available MCP Resources:**\n"]
        for res in all_resources:
            output.append(
                f"- **{res['name']}** (`{res['uri']}`)\n"
                f"  Server: {res['server']}\n"
                f"  {res['description']}\n"
            )
        
        return "\n".join(output)


class ReadMCPResourceTool(BaseTool):
    """Read content from an MCP resource."""
    
    name = "ReadMCPResource"
    description = """
    Read content from an MCP resource.
    
    Use this to:
    - Read files exposed by MCP servers
    - Fetch data from APIs
    - Access database queries
    
    Args:
        resource_uri: URI of the resource to read
    
    Returns:
        Content of the resource.
    """
    
    def __init__(self, mcp_manager: MCPManager):
        super().__init__()
        self.mcp_manager = mcp_manager
    
    async def _arun(self, resource_uri: str) -> str:
        """Read resource from appropriate server."""
        # Find which server has this resource
        for client in self.mcp_manager.clients.values():
            if resource_uri in client.resources:
                result = await client.read_resource(resource_uri)
                return self._format_result(result)
        
        return f"Resource not found: {resource_uri}"
    
    def _format_result(self, result: ReadResourceResult) -> str:
        """Format resource content for display."""
        if result.contents:
            # Handle different content types
            content = result.contents[0]
            if hasattr(content, "text"):
                return content.text
            elif hasattr(content, "blob"):
                return f"[Binary data: {len(content.blob)} bytes]"
        
        return "[Empty resource]"
```

**Prompts Support:**

```python
class ListMCPPromptsTool(BaseTool):
    """List prompts available from MCP servers."""
    
    name = "ListMCPPrompts"
    description = """
    List all prompt templates from connected MCP servers.
    
    Prompts are reusable templates with arguments.
    
    Returns:
        List of prompts with name, description, and arguments.
    """
    
    async def _arun(self) -> str:
        """List prompts from all servers."""
        all_prompts = []
        
        for server_name, client in self.mcp_manager.clients.items():
            prompts = await client.list_prompts()
            for prompt in prompts:
                all_prompts.append({
                    "server": server_name,
                    "name": prompt.name,
                    "description": prompt.description,
                    "arguments": [arg.name for arg in prompt.arguments] if prompt.arguments else [],
                })
        
        if not all_prompts:
            return "No MCP prompts available."
        
        # Format
        output = ["**Available MCP Prompts:**\n"]
        for prompt in all_prompts:
            args_str = f" ({', '.join(prompt['arguments'])})" if prompt['arguments'] else ""
            output.append(
                f"- **{prompt['name']}**{args_str}\n"
                f"  Server: {prompt['server']}\n"
                f"  {prompt['description']}\n"
            )
        
        return "\n".join(output)


class GetMCPPromptTool(BaseTool):
    """Get a prompt template from an MCP server."""
    
    name = "GetMCPPrompt"
    description = """
    Retrieve a prompt template with arguments filled in.
    
    Args:
        prompt_name: Name of the prompt
        arguments: Dictionary of argument values (optional)
    
    Returns:
        Filled-in prompt text.
    """
    
    async def _arun(
        self,
        prompt_name: str,
        arguments: Optional[dict] = None,
    ) -> str:
        """Get prompt from appropriate server."""
        for client in self.mcp_manager.clients.values():
            if prompt_name in client.prompts:
                result = await client.get_prompt(prompt_name, arguments)
                
                # Format messages
                output = []
                for message in result.messages:
                    output.append(f"**{message.role}:** {message.content.text}")
                
                return "\n\n".join(output)
        
        return f"Prompt not found: {prompt_name}"
```

### Testing Requirements

**Test File:** `tests/test_mcp_resources.py`

```python
import pytest
from src.mcp.client import MCPClient
from unittest.mock import AsyncMock, MagicMock


@pytest.mark.asyncio
async def test_list_resources():
    """Test listing MCP resources."""
    client = MCPClient(config=mock_config)
    
    # Mock session
    client.session = AsyncMock()
    client.session.list_resources.return_value = MagicMock(
        resources=[
            Resource(
                uri="file:///data.json",
                name="Data",
                description="Sample data file",
            )
        ]
    )
    
    await client.connect()
    resources = await client.list_resources()
    
    assert len(resources) == 1
    assert resources[0].name == "Data"


@pytest.mark.asyncio
async def test_read_resource():
    """Test reading resource content."""
    client = MCPClient(config=mock_config)
    client.session = AsyncMock()
    
    # Mock read_resource
    client.session.read_resource.return_value = ReadResourceResult(
        contents=[
            TextContent(text="Resource content here")
        ]
    )
    
    client.resources = {
        "file:///data.json": Resource(uri="file:///data.json", name="Data")
    }
    
    result = await client.read_resource("file:///data.json")
    
    assert result.contents[0].text == "Resource content here"


@pytest.mark.asyncio
async def test_get_prompt_with_arguments():
    """Test getting prompt with arguments filled."""
    client = MCPClient(config=mock_config)
    client.session = AsyncMock()
    
    client.session.get_prompt.return_value = GetPromptResult(
        messages=[
            PromptMessage(
                role="user",
                content=TextContent(text="Write a {language} function for {task}"),
            )
        ]
    )
    
    client.prompts = {
        "code-generator": Prompt(name="code-generator")
    }
    
    result = await client.get_prompt(
        "code-generator",
        arguments={"language": "Python", "task": "sorting"},
    )
    
    assert len(result.messages) == 1
    assert "Python" in result.messages[0].content.text
```

### Success Criteria

- [ ] List prompts from MCP servers
- [ ] Get prompt with arguments filled
- [ ] List resources from MCP servers
- [ ] Read resource content
- [ ] Test coverage >70%

---

## Deliverable 2: Multi-Server Connection Pooling

### Problem Statement

Currently, only one MCP server can be connected at a time. TypeScript supports multiple servers simultaneously.

Need connection pool to manage multiple servers.

### Solution Design

**Architecture:**
```
┌──────────────────────────────────────┐
│        MCPManager (enhanced)         │
│  - clients: dict[str, MCPClient]     │
│  - connect_all()                     │
│  - disconnect_all()                  │
│  - get_all_tools()                   │
│  - route_tool_call()                 │
└──────────────────────────────────────┘
```

**Implementation:**

**Update `src/mcp/manager.py`:**

```python
class MCPManager:
    """Manage multiple MCP server connections."""
    
    def __init__(self, config: MCPConfig):
        self.config = config
        self.clients: dict[str, MCPClient] = {}
        self.server_configs: dict[str, MCPServerConfig] = {}
    
    async def connect_all(self):
        """Connect to all configured MCP servers."""
        # Load server configs
        self.server_configs = await self.config.load_servers()
        
        # Connect to each server
        for server_name, server_config in self.server_configs.items():
            try:
                client = MCPClient(server_config)
                await client.connect()
                self.clients[server_name] = client
                logger.info(f"Connected to MCP server: {server_name}")
            except Exception as e:
                logger.error(f"Failed to connect to {server_name}: {e}")
    
    async def disconnect_all(self):
        """Disconnect from all MCP servers."""
        for server_name, client in self.clients.items():
            try:
                await client.disconnect()
                logger.info(f"Disconnected from: {server_name}")
            except Exception as e:
                logger.error(f"Error disconnecting {server_name}: {e}")
        
        self.clients.clear()
    
    async def get_all_tools(self) -> dict[str, BaseTool]:
        """Get tools from all connected servers."""
        all_tools = {}
        
        for server_name, client in self.clients.items():
            server_tools = client.get_tools()
            
            # Prefix tool names with server name to avoid collisions
            for tool_name, tool in server_tools.items():
                prefixed_name = f"{server_name}:{tool_name}"
                all_tools[prefixed_name] = tool
        
        return all_tools
    
    async def route_tool_call(
        self,
        tool_name: str,
        args: dict,
    ) -> ToolResult:
        """Route tool call to appropriate server."""
        # Parse server prefix
        if ":" in tool_name:
            server_name, actual_tool_name = tool_name.split(":", 1)
        else:
            # Try to find tool in any server
            for server_name, client in self.clients.items():
                if tool_name in client.tools:
                    actual_tool_name = tool_name
                    break
            else:
                raise ValueError(f"Tool not found: {tool_name}")
        
        # Get client
        if server_name not in self.clients:
            raise ValueError(f"Server not connected: {server_name}")
        
        client = self.clients[server_name]
        
        # Execute tool
        return await client.call_tool(actual_tool_name, args)
    
    async def reload_server(self, server_name: str):
        """Reload a specific server."""
        if server_name in self.clients:
            await self.clients[server_name].disconnect()
            del self.clients[server_name]
        
        if server_name in self.server_configs:
            config = self.server_configs[server_name]
            client = MCPClient(config)
            await client.connect()
            self.clients[server_name] = client
    
    async def add_server(
        self,
        server_name: str,
        command: str,
        args: Optional[list[str]] = None,
        env: Optional[dict] = None,
    ):
        """Add and connect to a new server."""
        config = MCPServerConfig(
            name=server_name,
            command=command,
            args=args or [],
            env=env or {},
        )
        
        # Save to config
        await self.config.add_server(config)
        self.server_configs[server_name] = config
        
        # Connect
        client = MCPClient(config)
        await client.connect()
        self.clients[server_name] = client
    
    async def remove_server(self, server_name: str):
        """Remove and disconnect from a server."""
        if server_name in self.clients:
            await self.clients[server_name].disconnect()
            del self.clients[server_name]
        
        if server_name in self.server_configs:
            await self.config.remove_server(server_name)
            del self.server_configs[server_name]
```

### Testing Requirements

**Test File:** `tests/test_mcp_manager.py`

```python
@pytest.mark.asyncio
async def test_connect_multiple_servers():
    """Test connecting to multiple MCP servers."""
    manager = MCPManager(config=mock_config)
    
    # Mock two servers
    manager.server_configs = {
        "server1": MCPServerConfig(name="server1", command="mcp-server-1"),
        "server2": MCPServerConfig(name="server2", command="mcp-server-2"),
    }
    
    await manager.connect_all()
    
    assert len(manager.clients) == 2
    assert "server1" in manager.clients
    assert "server2" in manager.clients


@pytest.mark.asyncio
async def test_get_all_tools_with_prefixes():
    """Test that tools from multiple servers have prefixed names."""
    manager = MCPManager(config=mock_config)
    
    # Mock clients with tools
    manager.clients = {
        "server1": MockClient(tools={"search": MockTool()}),
        "server2": MockClient(tools={"fetch": MockTool()}),
    }
    
    all_tools = await manager.get_all_tools()
    
    assert "server1:search" in all_tools
    assert "server2:fetch" in all_tools


@pytest.mark.asyncio
async def test_route_tool_call():
    """Test routing tool call to correct server."""
    manager = MCPManager(config=mock_config)
    
    mock_client = AsyncMock()
    mock_client.call_tool.return_value = ToolResult(success=True)
    manager.clients = {"server1": mock_client}
    
    result = await manager.route_tool_call("server1:search", {"query": "test"})
    
    mock_client.call_tool.assert_called_once_with("search", {"query": "test"})
    assert result.success is True
```

### Success Criteria

- [ ] Connect to multiple MCP servers simultaneously
- [ ] Tools from different servers have unique names
- [ ] Tool calls routed to correct server
- [ ] Can add/remove servers at runtime
- [ ] Test coverage >70%

---

## Deliverable 3: AskUserQuestion Tool

### Problem Statement

Need ability to prompt user for input during execution (like TypeScript's AskUserQuestionTool).

Use cases:
- Confirm destructive actions
- Request clarification
- Get additional parameters

### Solution Design

**Implementation:**

```python
# src/tools/ask_user_question.py
from langchain_core.tools import BaseTool
from typing import Optional


class AskUserQuestionTool(BaseTool):
    """Ask the user a question and wait for their response."""
    
    name = "AskUserQuestion"
    description = """
    Ask the user a question and wait for their typed response.
    
    Use this when you need:
    - Clarification on ambiguous requests
    - Additional parameters not provided initially
    - Confirmation before destructive actions
    - User preferences or choices
    
    Args:
        question: The question to ask the user
        default: Optional default value
    
    Returns:
        The user's text response.
    """
    
    def __init__(self, tui_app):
        super().__init__()
        self.tui_app = tui_app
    
    async def _arun(
        self,
        question: str,
        default: Optional[str] = None,
    ) -> str:
        """Ask question and wait for response."""
        # Show question to user
        prompt = question
        if default:
            prompt += f" (default: {default})"
        
        # Get user input
        response = await self.tui_app.prompt_user(prompt)
        
        # Use default if empty
        if not response.strip() and default:
            return default
        
        return response
```

**Integration with TUI:**

```python
# src/tui/tui_app.py
class ClaudeCodeTUI:
    async def prompt_user(self, question: str) -> str:
        """Prompt user for input (used by AskUserQuestion tool)."""
        # Show question
        self.console.print(f"\n[bold yellow]Question:[/bold yellow] {question}")
        
        # Get input
        from textual.widgets import Input
        
        input_widget = Input(placeholder="Type your answer...")
        await self.mount(input_widget)
        input_widget.focus()
        
        # Wait for submission
        response = await input_widget.wait_for_submit()
        
        # Remove input widget
        await input_widget.remove()
        
        return response
```

### Testing Requirements

**Test File:** `tests/test_ask_user_question.py`

```python
@pytest.mark.asyncio
async def test_ask_user_question():
    """Test asking user a question."""
    mock_tui = AsyncMock()
    mock_tui.prompt_user.return_value = "Yes, proceed"
    
    tool = AskUserQuestionTool(tui_app=mock_tui)
    
    response = await tool._arun(question="Should I delete this file?")
    
    assert response == "Yes, proceed"
    mock_tui.prompt_user.assert_called_once()


@pytest.mark.asyncio
async def test_ask_user_question_with_default():
    """Test default value when user provides empty response."""
    mock_tui = AsyncMock()
    mock_tui.prompt_user.return_value = ""  # Empty response
    
    tool = AskUserQuestionTool(tui_app=mock_tui)
    
    response = await tool._arun(
        question="Enter filename:",
        default="output.txt",
    )
    
    assert response == "output.txt"
```

### Success Criteria

- [ ] Prompt user for input during execution
- [ ] Support default values
- [ ] Return user's typed response
- [ ] Test coverage >60%

---

## Deliverable 4: Session Metadata

### Problem Statement

Sessions currently have no metadata - can't search, filter, or organize them.

TypeScript supports:
- Session titles
- Tags
- Timestamps
- Search/filter

### Solution Design

**Data Model:**

```python
# src/session/models.py
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class SessionMetadata:
    """Metadata for a conversation session."""
    
    session_id: str
    title: Optional[str] = None
    tags: list[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    message_count: int = 0
    total_tokens: int = 0
    
    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "session_id": self.session_id,
            "title": self.title,
            "tags": self.tags,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "message_count": self.message_count,
            "total_tokens": self.total_tokens,
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "SessionMetadata":
        """Deserialize from dictionary."""
        return cls(
            session_id=data["session_id"],
            title=data.get("title"),
            tags=data.get("tags", []),
            created_at=datetime.fromisoformat(data["created_at"]),
            updated_at=datetime.fromisoformat(data["updated_at"]),
            message_count=data.get("message_count", 0),
            total_tokens=data.get("total_tokens", 0),
        )
```

**Storage:**

```python
# src/session/metadata_store.py
import json
from pathlib import Path


class SessionMetadataStore:
    """Store and query session metadata."""
    
    def __init__(self, metadata_dir: Path):
        self.metadata_dir = metadata_dir
        self.metadata_dir.mkdir(parents=True, exist_ok=True)
    
    async def save_metadata(self, metadata: SessionMetadata):
        """Save session metadata."""
        metadata_file = self.metadata_dir / f"{metadata.session_id}.json"
        
        with open(metadata_file, "w") as f:
            json.dump(metadata.to_dict(), f, indent=2)
    
    async def load_metadata(self, session_id: str) -> Optional[SessionMetadata]:
        """Load session metadata."""
        metadata_file = self.metadata_dir / f"{session_id}.json"
        
        if not metadata_file.exists():
            return None
        
        with open(metadata_file) as f:
            data = json.load(f)
        
        return SessionMetadata.from_dict(data)
    
    async def list_all(self) -> list[SessionMetadata]:
        """List all session metadata."""
        metadata_list = []
        
        for metadata_file in self.metadata_dir.glob("*.json"):
            with open(metadata_file) as f:
                data = json.load(f)
            metadata_list.append(SessionMetadata.from_dict(data))
        
        # Sort by updated_at (most recent first)
        metadata_list.sort(key=lambda m: m.updated_at, reverse=True)
        
        return metadata_list
    
    async def search(
        self,
        query: Optional[str] = None,
        tags: Optional[list[str]] = None,
    ) -> list[SessionMetadata]:
        """Search sessions by title/tags."""
        all_metadata = await self.list_all()
        
        results = []
        for metadata in all_metadata:
            # Filter by query (title contains)
            if query and metadata.title:
                if query.lower() not in metadata.title.lower():
                    continue
            
            # Filter by tags
            if tags:
                if not any(tag in metadata.tags for tag in tags):
                    continue
            
            results.append(metadata)
        
        return results
```

**Commands:**

```python
# src/commands/session.py
async def session_list_command() -> str:
    """List all sessions with metadata."""
    store = get_metadata_store()
    sessions = await store.list_all()
    
    if not sessions:
        return "No sessions found."
    
    lines = ["**Recent Sessions:**\n"]
    for session in sessions[:10]:  # Show last 10
        title = session.title or session.session_id[:8]
        tags_str = f" [{', '.join(session.tags)}]" if session.tags else ""
        lines.append(
            f"- **{title}**{tags_str}\n"
            f"  ID: {session.session_id}\n"
            f"  Updated: {session.updated_at.strftime('%Y-%m-%d %H:%M')}\n"
            f"  Messages: {session.message_count}\n"
        )
    
    return "\n".join(lines)


async def session_rename_command(title: str) -> str:
    """Rename current session."""
    session = get_current_session()
    metadata = await session.get_metadata()
    
    metadata.title = title
    metadata.updated_at = datetime.now()
    
    await session.save_metadata(metadata)
    
    return f"✅ Session renamed to: {title}"


async def session_tag_command(tags: list[str]) -> str:
    """Add tags to current session."""
    session = get_current_session()
    metadata = await session.get_metadata()
    
    # Add new tags
    for tag in tags:
        if tag not in metadata.tags:
            metadata.tags.append(tag)
    
    metadata.updated_at = datetime.now()
    await session.save_metadata(metadata)
    
    return f"✅ Added tags: {', '.join(tags)}"
```

### Testing Requirements

**Test File:** `tests/test_session_metadata.py`

```python
@pytest.mark.asyncio
async def test_save_and_load_metadata(tmp_path):
    """Test saving and loading metadata."""
    store = SessionMetadataStore(metadata_dir=tmp_path)
    
    metadata = SessionMetadata(
        session_id="test-123",
        title="Test Session",
        tags=["python", "testing"],
    )
    
    await store.save_metadata(metadata)
    
    loaded = await store.load_metadata("test-123")
    
    assert loaded.session_id == "test-123"
    assert loaded.title == "Test Session"
    assert "python" in loaded.tags


@pytest.mark.asyncio
async def test_search_by_title(tmp_path):
    """Test searching sessions by title."""
    store = SessionMetadataStore(metadata_dir=tmp_path)
    
    await store.save_metadata(SessionMetadata(session_id="1", title="Python Project"))
    await store.save_metadata(SessionMetadata(session_id="2", title="JavaScript Project"))
    
    results = await store.search(query="Python")
    
    assert len(results) == 1
    assert results[0].title == "Python Project"


@pytest.mark.asyncio
async def test_search_by_tags(tmp_path):
    """Test searching sessions by tags."""
    store = SessionMetadataStore(metadata_dir=tmp_path)
    
    await store.save_metadata(SessionMetadata(session_id="1", tags=["python", "web"]))
    await store.save_metadata(SessionMetadata(session_id="2", tags=["python", "cli"]))
    await store.save_metadata(SessionMetadata(session_id="3", tags=["javascript"]))
    
    results = await store.search(tags=["python"])
    
    assert len(results) == 2
```

### Success Criteria

- [ ] Save/load session metadata
- [ ] List all sessions with metadata
- [ ] Search by title and tags
- [ ] Rename sessions via command
- [ ] Add tags via command
- [ ] Test coverage >75%

---

## Deliverable 5: Final Commands

### /context Command

**Purpose:** Visualize context window usage.

```python
# src/commands/context.py
async def context_command() -> str:
    """Show context window usage breakdown."""
    runtime = get_runtime()
    budget = runtime.budget_tracker.get_current_budget()
    session = get_current_session()
    messages = await session.get_messages()
    
    # Calculate breakdown
    system_tokens = count_tokens(messages[0]) if messages else 0
    tool_tokens = sum(count_tokens(m) for m in messages if m.tool_calls)
    content_tokens = budget.total_tokens - system_tokens - tool_tokens
    
    usage_pct = budget.usage_ratio * 100
    remaining = budget.remaining
    
    return f"""**Context Window Usage**

📊 **Breakdown:**
- System prompt: {system_tokens:,} tokens
- Tool calls: {tool_tokens:,} tokens
- Content: {content_tokens:,} tokens
- **Total: {budget.total_tokens:,} / {budget.context_window:,}** ({usage_pct:.1f}%)

💾 **Remaining:** {remaining:,} tokens

{_render_usage_bar(budget.usage_ratio)}
"""


def _render_usage_bar(ratio: float, width: int = 40) -> str:
    """Render ASCII usage bar."""
    filled = int(ratio * width)
    bar = "█" * filled + "░" * (width - filled)
    
    if ratio < 0.5:
        color = "green"
    elif ratio < 0.75:
        color = "yellow"
    else:
        color = "red"
    
    return f"[{color}]{bar}[/{color}]"
```

### /summary Command

**Purpose:** AI-powered session summary.

```python
# src/commands/summary.py
async def summary_command() -> str:
    """Generate AI summary of session."""
    session = get_current_session()
    messages = await session.get_messages()
    
    # Build history text
    history = "\n\n".join(
        f"{msg.role}: {msg.content[:500]}"  # Truncate long messages
        for msg in messages[1:]  # Skip system message
    )
    
    # Call AI for summary
    provider = get_provider()
    summary_prompt = f"""Summarize this conversation in 2-3 paragraphs:

{history}

Focus on:
- Main topics discussed
- Key decisions made
- Files modified
- Current status
"""
    
    response = await provider.ainvoke([{"role": "user", "content": summary_prompt}])
    
    return f"**Session Summary**\n\n{response.content}"
```

### Success Criteria

- [ ] /context shows detailed usage breakdown
- [ ] /summary generates AI-powered summary
- [ ] Both commands work correctly
- [ ] Test coverage >60%

---

## Phase 3 Success Metrics

### Functional Requirements
- [ ] MCP prompts and resources discoverable and usable
- [ ] Multiple MCP servers work simultaneously
- [ ] AskUserQuestion tool prompts user correctly
- [ ] Session metadata stored and searchable
- [ ] /context and /summary commands functional

### Quality Requirements
- [ ] Test coverage >65% overall
- [ ] All tests passing
- [ ] mypy strict mode passing
- [ ] Documentation complete

### Documentation
- [ ] Update README with v1.0 features
- [ ] Add MCP resource examples
- [ ] Document session metadata
- [ ] Write migration guide from TypeScript

---

## v1.0 Release Checklist

After Phase 3 completion:

- [ ] All phase deliverables complete
- [ ] Test coverage >65%
- [ ] All tests green in CI
- [ ] mypy strict mode passing
- [ ] Documentation up-to-date
- [ ] CHANGELOG.md written
- [ ] Migration guide complete
- [ ] PyPI package metadata ready
- [ ] Demo video recorded
- [ ] Release notes drafted

**v1.0 Release Target:** End of week 6

---

## Post-v1.0 Plans

See `plan.md` for v1.1 and v2.0 roadmap.

**v1.1 Focus:** Planning tools, task management  
**v2.0 Focus:** Agent/Skill system, plugins, LSP integration

---

**Phase 3 Version:** 1.0  
**Last Updated:** 2026-04-03  
**Status:** Ready for implementation
