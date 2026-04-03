"""Unified slash-command registry for SimpleTUI.

Every slash command is declared once as a `SlashCommand` in `COMMANDS`.
Bypass-tier frozensets and autocomplete data are derived — do not duplicate
command names in other modules.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class BypassTier(StrEnum):
    """Whether a command can skip a busy / queued state (for future use)."""

    ALWAYS = "always"
    CONNECTING = "connecting"
    IMMEDIATE_UI = "immediate_ui"
    SIDE_EFFECT_FREE = "side_effect_free"
    QUEUED = "queued"


@dataclass(frozen=True, slots=True, kw_only=True)
class SlashCommand:
    """A single slash-command definition."""

    name: str
    """Canonical name (e.g. `/quit`)."""

    description: str
    """Short user-facing description."""

    bypass_tier: BypassTier
    """Queue-bypass classification."""

    hidden_keywords: str = ""
    """Space-separated terms for fuzzy / search (not shown in minimal help)."""

    aliases: tuple[str, ...] = ()
    """Alternative spellings (e.g. `("/q", "/exit")` for `/quit`)."""


COMMANDS: tuple[SlashCommand, ...] = (
    SlashCommand(
        name="/clear",
        description="Clear transcript (no echo)",
        bypass_tier=BypassTier.QUEUED,
        hidden_keywords="reset cls",
    ),
    SlashCommand(
        name="/context",
        description="Show context window usage breakdown",
        bypass_tier=BypassTier.QUEUED,
        hidden_keywords="tokens window usage",
    ),
    SlashCommand(
        name="/cost",
        description="Show token usage and estimated cost",
        bypass_tier=BypassTier.QUEUED,
        hidden_keywords="tokens usage price",
    ),
    SlashCommand(
        name="/doctor",
        description="Environment diagnostics",
        bypass_tier=BypassTier.QUEUED,
        hidden_keywords="health env",
    ),
    SlashCommand(
        name="/export",
        description="Export conversation to a .txt file",
        bypass_tier=BypassTier.QUEUED,
        hidden_keywords="save download",
    ),
    SlashCommand(
        name="/help",
        description="Show this help",
        bypass_tier=BypassTier.QUEUED,
    ),
    SlashCommand(
        name="/mcp",
        description="Manage MCP servers: /mcp [list|reconnect] [name]",
        bypass_tier=BypassTier.QUEUED,
        hidden_keywords="servers plugins tools",
    ),
    SlashCommand(
        name="/model",
        description="Show or set model name",
        bypass_tier=BypassTier.QUEUED,
        hidden_keywords="llm",
    ),
    SlashCommand(
        name="/quit",
        description="Exit TUI",
        bypass_tier=BypassTier.ALWAYS,
        hidden_keywords="close leave",
        aliases=("/q", "/exit"),
    ),
    SlashCommand(
        name="/resume",
        description="Resume session: /resume <session_id>",
        bypass_tier=BypassTier.QUEUED,
        hidden_keywords="continue restore",
    ),
    SlashCommand(
        name="/session",
        description="Manage sessions: /session [list|rename <title>|tag <tags>]",
        bypass_tier=BypassTier.QUEUED,
        hidden_keywords="metadata title tag rename",
    ),
    SlashCommand(
        name="/sessions",
        description="List recent sessions",
        bypass_tier=BypassTier.QUEUED,
        hidden_keywords="history threads",
    ),
    SlashCommand(
        name="/summary",
        description="Generate AI-powered session summary",
        bypass_tier=BypassTier.QUEUED,
        hidden_keywords="summarize recap",
    ),
)
# All implemented slash commands for this TUI (see module docstring).


def _build_bypass_set(tier: BypassTier) -> frozenset[str]:
    names: set[str] = set()
    for cmd in COMMANDS:
        if cmd.bypass_tier == tier:
            names.add(cmd.name)
            names.update(cmd.aliases)
    return frozenset(names)


ALWAYS_IMMEDIATE: frozenset[str] = _build_bypass_set(BypassTier.ALWAYS)
BYPASS_WHEN_CONNECTING: frozenset[str] = _build_bypass_set(BypassTier.CONNECTING)
IMMEDIATE_UI: frozenset[str] = _build_bypass_set(BypassTier.IMMEDIATE_UI)
SIDE_EFFECT_FREE: frozenset[str] = _build_bypass_set(BypassTier.SIDE_EFFECT_FREE)
QUEUE_BOUND: frozenset[str] = _build_bypass_set(BypassTier.QUEUED)

ALL_CLASSIFIED: frozenset[str] = (
    ALWAYS_IMMEDIATE
    | BYPASS_WHEN_CONNECTING
    | IMMEDIATE_UI
    | SIDE_EFFECT_FREE
    | QUEUE_BOUND
)


# Autocomplete: (name, description, hidden_keywords) for future rich UI
SLASH_COMMANDS: list[tuple[str, str, str]] = [
    (cmd.name, cmd.description, cmd.hidden_keywords) for cmd in COMMANDS
]

MAX_SUGGESTIONS = 10
"""UI cap for completion popups (future)."""


def _build_autocomplete_name_list() -> tuple[str, ...]:
    ordered: list[str] = []
    for cmd in COMMANDS:
        ordered.append(cmd.name)
        ordered.extend(cmd.aliases)
    return tuple(sorted(set(ordered)))


ALL_AUTOCOMPLETE_STRINGS: tuple[str, ...] = _build_autocomplete_name_list()
"""Sorted canonical names and aliases for Tab / ghost suggester."""


def first_token(line: str) -> str:
    """First whitespace-delimited token, lowercased."""
    return line.strip().split(maxsplit=1)[0].lower()


def resolve_canonical(first_token_str: str) -> str | None:
    """Map first token (e.g. `/exit`) to canonical command name (`/quit`)."""
    ft = first_token_str.lower()
    if ft == "/resume":
        return "/resume"
    if ft == "/model":
        return "/model"
    for cmd in COMMANDS:
        if ft == cmd.name.lower():
            return cmd.name
        if any(ft == a.lower() for a in cmd.aliases):
            return cmd.name
    return None


def resolve_line(line: str) -> str | None:
    """Canonical command for a full input line, or None if unknown."""
    if not line.strip().startswith("/"):
        return None
    return resolve_canonical(first_token(line))


def is_clear_command(line: str) -> bool:
    """True for `/clear` (canonical)."""
    return resolve_line(line) == "/clear"


def is_exit_command(line: str) -> bool:
    """True if line invokes quit (canonical `/quit` or aliases)."""
    return resolve_line(line) == "/quit"


def format_help_commands_block() -> str:
    """Build the Commands: section from `COMMANDS` only."""
    lines: list[str] = ["Commands:"]
    for cmd in COMMANDS:
        alias_note = ""
        if cmd.aliases:
            alias_note = f" (aliases: {', '.join(cmd.aliases)})"
        lines.append(f"  {cmd.name}{alias_note}")
        lines.append(f"      {cmd.description}")
    return "\n".join(lines)
