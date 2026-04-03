"""Sub-agent models and types."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class AgentType(str, Enum):
    LOCAL_AGENT = "local_agent"
    REMOTE_AGENT = "remote_agent"
    IN_PROCESS_TEAMMATE = "in_process_teammate"
    LOCAL_WORKFLOW = "local_workflow"


class AgentId:
    """Unique identifier for an agent."""

    _id: str
    _type: AgentType

    def __init__(self, prefix: str, agent_type: AgentType) -> None:
        self._id = f"{prefix}{uuid.uuid4().hex[:8]}"
        self._type = agent_type

    @classmethod
    def local(cls, agent_id: str | None = None) -> AgentId:
        """Create a local agent ID with 'a' prefix."""
        inst = cls.__new__(cls)
        inst._id = agent_id or f"a{uuid.uuid4().hex[:8]}"
        inst._type = AgentType.LOCAL_AGENT
        return inst

    @classmethod
    def remote(cls, agent_id: str | None = None) -> AgentId:
        """Create a remote agent ID with 'r' prefix."""
        inst = cls.__new__(cls)
        inst._id = agent_id or f"r{uuid.uuid4().hex[:8]}"
        inst._type = AgentType.REMOTE_AGENT
        return inst

    @classmethod
    def teammate(cls, agent_id: str | None = None) -> AgentId:
        """Create an in-process teammate ID with 't' prefix."""
        inst = cls.__new__(cls)
        inst._id = agent_id or f"t{uuid.uuid4().hex[:8]}"
        inst._type = AgentType.IN_PROCESS_TEAMMATE
        return inst

    @property
    def id(self) -> str:
        return self._id

    @property
    def type(self) -> AgentType:
        return self._type

    def __str__(self) -> str:
        return self._id

    def __repr__(self) -> str:
        return f"AgentId({self._id}, type={self._type.value})"

    def __eq__(self, other: object) -> bool:
        if isinstance(other, AgentId):
            return self._id == other._id
        return False

    def __hash__(self) -> int:
        return hash(self._id)


class AgentDefinition(BaseModel):
    """Definition of an agent to spawn."""

    name: str
    agent_type: AgentType = AgentType.LOCAL_AGENT
    prompt: str | None = None
    mcp_servers: list[str] = Field(default_factory=list)
    tool_names: list[str] = Field(default_factory=list)


class AgentTaskResult(BaseModel):
    """Result from an agent task execution."""

    agent_id: str
    success: bool
    messages: list[dict[str, Any]] = Field(default_factory=list)
    error: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class SubagentContext(BaseModel):
    """Context passed to a subagent."""

    agent_id: str
    parent_agent_id: str | None = None
    shared_app_state: dict[str, Any] = Field(default_factory=dict)
    abort_on_shutdown: bool = True


@dataclass
class AgentTask:
    """A task to be executed by an agent."""

    task_id: str
    agent_definition: AgentDefinition
    prompt_messages: list[dict[str, Any]]
    context: SubagentContext | None = None
    result: AgentTaskResult | None = None
    status: str = "pending"


@dataclass
class AgentExecutorConfig:
    """Configuration for agent execution."""

    max_turns: int = 8
    max_tokens: int | None = None
    timeout: float | None = None
    system_prompt: str | None = None
