from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field


Role = Literal["user", "assistant", "system", "progress", "tool"]


class Usage(BaseModel):
    input_tokens: int = 0
    output_tokens: int = 0


class Message(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    role: Role
    content: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    metadata: dict[str, Any] = Field(default_factory=dict)
    usage: Usage | None = None


class SessionRecord(BaseModel):
    session_id: str
    message: Message
