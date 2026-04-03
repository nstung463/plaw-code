from __future__ import annotations

from typing import Callable

from commands.models import Command


class CommandRegistry:
    def __init__(self) -> None:
        self._commands: dict[str, Command] = {}

    def register(self, command: Command) -> None:
        self._commands[command.name] = command
        for alias in command.aliases:
            self._commands[alias] = command

    def get(self, name: str) -> Command | None:
        return self._commands.get(name)

    def list_all(self) -> list[Command]:
        seen: set[str] = set()
        unique: list[Command] = []
        for cmd in self._commands.values():
            if cmd.name not in seen:
                seen.add(cmd.name)
                unique.append(cmd)
        return sorted(unique, key=lambda c: c.name)

    def get_visible(self) -> list[Command]:
        return [
            cmd for cmd in self.list_all() if not cmd.is_hidden and cmd.is_enabled()
        ]

    def get_user_invocable(self) -> list[Command]:
        return [cmd for cmd in self.get_visible() if cmd.user_invocable]
