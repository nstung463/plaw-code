from __future__ import annotations

import json
from pathlib import Path

import typer
from models.messages import Message
from permissions.models import PermissionMode, ToolPermissionContext
from permissions.rule_parser import permission_rule_value_from_string
from rich.console import Console
from rich.panel import Panel

OUTPUT_FORMATS = {"text", "json", "stream-json"}
INPUT_FORMATS = {"text", "json", "stream-json"}

TOOL_ALIASES: dict[str, str] = {
    "read": "file_read",
    "write": "file_write",
    "edit": "file_edit",
    "glob": "glob_search",
    "grep": "grep_search",
    "bash": "shell_command",
    "shell": "shell_command",
    "notebookedit": "NotebookEdit",
    "webfetch": "WebFetch",
    "websearch": "WebSearch",
}


def coalesce_assistant_chunks(messages: list[Message]) -> list[Message]:
    collapsed: list[Message] = []
    for message in messages:
        if (
            message.role == "assistant"
            and collapsed
            and collapsed[-1].role == "assistant"
        ):
            collapsed[-1].content += message.content
            continue
        collapsed.append(message)
    return collapsed



def print_text_output(
    console: Console,
    session_id: str,
    messages: list[Message],
) -> None:
    role_styles = {
        "user": "cyan",
        "assistant": "green",
        "tool": "magenta",
        "system": "yellow",
    }

    console.print()
    console.rule(f"session: {session_id}")
    console.print()

    for index, message in enumerate(messages, start=1):
        role = message.role.strip().lower() if message.role else "unknown"
        style = role_styles.get(role, "white")
        title = f"{index}. {role}"
        content = message.content.strip() if message.content else ""
        if not content:
            content = "<empty>"

        console.print(
            Panel(
                content,
                title=title,
                title_align="left",
                border_style=style,
                padding=(0, 1),
            )
        )
        console.print()


def print_non_text_output(
    console: Console,
    output_format: str,
    session_id: str,
    messages: list[Message],
) -> None:
    if output_format == "json":
        payload = {
            "session_id": session_id,
            "messages": [
                {"role": message.role, "content": message.content}
                for message in messages
            ],
        }
        console.print(json.dumps(payload, ensure_ascii=False), markup=False)
        return

    for message in messages:
        event = {
            "type": "message",
            "session_id": session_id,
            "role": message.role,
            "content": message.content,
        }
        console.print(json.dumps(event, ensure_ascii=False), markup=False)


def resolve_permission_mode(
    permission_mode: PermissionMode | None,
    dangerously_skip_permissions: bool,
) -> PermissionMode | None:
    if dangerously_skip_permissions:
        return PermissionMode.BYPASS_PERMISSIONS
    return permission_mode


def resolve_prompt(prompt_arg: str | None, prompt_option: str | None) -> str:
    prompt = prompt_option if prompt_option is not None else prompt_arg
    if prompt is None or not prompt.strip():
        raise typer.BadParameter(
            "Provide a prompt via positional argument or -p/--prompt."
        )
    return prompt


def build_system_prompt(
    system_prompt: str | None,
    append_system_prompt: str | None,
    system_prompt_file: Path | None,
) -> str | None:
    resolved = system_prompt
    if system_prompt_file is not None:
        resolved = system_prompt_file.read_text(encoding="utf-8")
    if append_system_prompt:
        base = (resolved or "").strip()
        resolved = (
            f"{base}\n\n{append_system_prompt}".strip()
            if base
            else append_system_prompt
        )
    return resolved


def apply_disallowed_tools(
    permission_context: ToolPermissionContext,
    disallowed_tools: list[str],
    available_tool_names: list[str],
) -> None:
    if not disallowed_tools:
        return

    normalized: list[str] = []
    for rule in disallowed_tools:
        raw = rule.strip()
        if not raw:
            raise typer.BadParameter("--disallowed-tools cannot contain empty values")
        tool_name, content = permission_rule_value_from_string(raw)
        mapped = TOOL_ALIASES.get(tool_name.lower(), tool_name)
        normalized.append(f"{mapped}({content})" if content is not None else mapped)

    deny_base_names = {permission_rule_value_from_string(r)[0] for r in normalized}
    unknown = sorted(name for name in deny_base_names if name not in available_tool_names)
    if unknown:
        valid = ", ".join(sorted(available_tool_names))
        raise typer.BadParameter(
            f"Unknown --disallowed-tools values after mapping: {', '.join(unknown)}. Valid tools: {valid}"
        )

    existing = list(permission_context.always_deny_rules.get("cliArg", []))
    permission_context.always_deny_rules["cliArg"] = existing + normalized


def _normalize_allowed_tool_rule(rule: str) -> str:
    raw = rule.strip()
    if not raw:
        raise typer.BadParameter("--allowed-tools cannot contain empty values")
    tool_name, content = permission_rule_value_from_string(raw)
    mapped = TOOL_ALIASES.get(tool_name.lower(), tool_name)
    if content is None:
        return mapped
    return f"{mapped}({content})"


def apply_allowed_tools(
    permission_context: ToolPermissionContext,
    allowed_tools: list[str],
    available_tool_names: list[str],
) -> None:
    if not allowed_tools:
        return

    normalized = [_normalize_allowed_tool_rule(rule) for rule in allowed_tools]
    allowed_base_names = {
        permission_rule_value_from_string(rule)[0] for rule in normalized
    }
    unknown = sorted(name for name in allowed_base_names if name not in available_tool_names)
    if unknown:
        valid = ", ".join(sorted(available_tool_names))
        unknown_str = ", ".join(unknown)
        raise typer.BadParameter(
            f"Unknown --allowed-tools values after mapping: {unknown_str}. Valid tools: {valid}"
        )

    permission_context.always_allow_rules["cliArg"] = normalized
    permission_context.always_deny_rules["cliArg"] = [
        name for name in available_tool_names if name not in allowed_base_names
    ]
