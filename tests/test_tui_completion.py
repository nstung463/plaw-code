"""TUI slash completion and history helpers."""

from __future__ import annotations

import asyncio

from tui.history import Completer, SlashCommandSuggester, _longest_common_prefix
from tui.slash_registry import is_exit_command, resolve_canonical


def test_slash_registry_aliases() -> None:
    assert resolve_canonical("/exit") == "/quit"
    assert resolve_canonical("/q") == "/quit"
    assert is_exit_command("  /exit  ")
    assert not is_exit_command("/help")


def test_longest_common_prefix() -> None:
    assert _longest_common_prefix(["/help", "/history"]) == "/h"
    assert _longest_common_prefix(["/help"]) == "/help"


def test_completer_single_match() -> None:
    c = Completer()
    assert c.complete("/hel") == "/help"


def test_completer_tab_cycles() -> None:
    c = Completer()
    first = c.complete("/")
    second = c.complete("/")
    assert first.startswith("/")
    assert second.startswith("/")
    assert first != second or len(c.get_matches("/")) <= 1


def test_slash_suggester_unique_prefix() -> None:
    s = SlashCommandSuggester()
    assert asyncio.run(s.get_suggestion("/hel")) == "/help"


def test_slash_suggester_common_prefix() -> None:
    s = SlashCommandSuggester(["/help", "/history"])
    # Extends "/" with shared prefix of all matches.
    assert asyncio.run(s.get_suggestion("/")) == "/h"
