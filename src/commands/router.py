from __future__ import annotations

import re
from typing import Any, Callable, Optional

from commands.models import Command
from commands.registry import CommandRegistry

COMMON_HELP_ARGS = {"--help", "-h", "help"}
COMMON_INFO_ARGS = {"--info", "--version", "-v", "version"}


class CommandRouter:
    def __init__(self, registry: CommandRegistry) -> None:
        self.registry = registry
        self._slash_pattern = re.compile(r"^/(\S+)(?:\s+(.*))?$")

    def parse(self, input_str: str) -> Optional[tuple[str, str, Command]]:
        match = self._slash_pattern.match(input_str.strip())
        if not match:
            return None
        name, args = match.groups()
        command = self.registry.get(name)
        if command:
            return (name, args or "", command)
        return None

    def route(
        self,
        input_str: str,
        context: dict[str, Any],
        on_done: Callable[[Optional[str]], None],
    ) -> bool:
        parsed = self.parse(input_str)
        if not parsed:
            return False
        name, args, command = parsed
        if command.handler:
            command.handler(args, context, on_done)
            return True
        return False

    def is_command(self, input_str: str) -> bool:
        return self._slash_pattern.match(input_str.strip()) is not None
