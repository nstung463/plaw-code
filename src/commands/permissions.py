from __future__ import annotations

from typing import Any, Callable

from commands.models import Command
from commands.router import COMMON_INFO_ARGS


def handle_permissions(
    args: str, context: dict[str, Any], on_done: Callable[[str | None], None]
) -> None:
    permission_context = context.get("permission_context")
    persist_permissions = context.get("persist_permissions")

    if args.strip() in COMMON_INFO_ARGS:
        if permission_context:
            lines = [
                "Current permission rules:",
                f"  Mode: {permission_context.mode.value}",
                f"  Always allow rules: {len(permission_context.always_allow_rules)} sources",
                f"  Always deny rules: {len(permission_context.always_deny_rules)} sources",
            ]
            on_done("\n".join(lines))
        else:
            on_done("Permission context not initialized.")
        return

    raw = args.strip()
    if not raw:
        if permission_context:
            lines = [
                "Permission settings:",
                f"  Mode: {permission_context.mode.value}",
                "",
                "Always allow rules by source:",
            ]
            for source, rules in permission_context.always_allow_rules.items():
                for rule in rules:
                    lines.append(f"  [{source}] {rule}")
            lines.append("")
            lines.append("Always deny rules by source:")
            for source, rules in permission_context.always_deny_rules.items():
                for rule in rules:
                    lines.append(f"  [{source}] {rule}")
            on_done("\n".join(lines))
        else:
            on_done("Permission mode: default\nNo custom rules configured.")
        return

    action, _, remainder = raw.partition(" ")
    tool_name = remainder.strip()

    if action == "allow" and tool_name:
        if permission_context:
            if "userSettings" not in permission_context.always_allow_rules:
                permission_context.always_allow_rules["userSettings"] = []
            permission_context.always_allow_rules["userSettings"].append(tool_name)
            if callable(persist_permissions):
                persist_permissions()
        on_done(f"Added always-allow rule for {tool_name}")
        return

    if action == "deny" and tool_name:
        if permission_context:
            if "userSettings" not in permission_context.always_deny_rules:
                permission_context.always_deny_rules["userSettings"] = []
            permission_context.always_deny_rules["userSettings"].append(tool_name)
            if callable(persist_permissions):
                persist_permissions()
        on_done(f"Added always-deny rule for {tool_name}")
        return

    if action == "ask" and tool_name:
        if permission_context:
            if "userSettings" not in permission_context.always_ask_rules:
                permission_context.always_ask_rules["userSettings"] = []
            permission_context.always_ask_rules["userSettings"].append(tool_name)
            if callable(persist_permissions):
                persist_permissions()
        on_done(f"Added always-ask rule for {tool_name}")
        return

    on_done("Usage: /permissions [allow|deny|ask <tool>] [--info]")


COMMAND = Command(
    name="permissions",
    description="Manage permission rules",
    aliases=["perm"],
    handler=handle_permissions,
)
