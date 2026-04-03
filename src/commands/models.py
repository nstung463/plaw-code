from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable


class CommandType(str, Enum):
    PROMPT = "prompt"
    LOCAL = "local"
    LOCAL_JSX = "local-jsx"


@dataclass
class Command:
    name: str
    description: str
    command_type: CommandType = CommandType.LOCAL
    aliases: list[str] = field(default_factory=list)
    argument_hint: str | None = None
    when_to_use: str | None = None
    version: str | None = None
    disable_model_invocation: bool = False
    user_invocable: bool = True
    is_enabled: Callable[[], bool] = field(default_factory=lambda: lambda: True)  # type: ignore[assignment]
    is_hidden: bool = False
    availability: list[str] = field(default_factory=list)
    handler: (
        Callable[[str, dict[str, Any], Callable[[str | None], None]], None] | None
    ) = None
    availability_check: Callable[[], bool] | None = None
