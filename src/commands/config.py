from __future__ import annotations

from typing import Any, Callable

from commands.models import Command
from commands.router import COMMON_INFO_ARGS


def handle_config(
    args: str, context: dict[str, Any], on_done: Callable[[str | None], None]
) -> None:
    if args.strip() in COMMON_INFO_ARGS:
        on_done("Configuration: (use /config <key> to get value)")
        return

    config = context.get("config", {})
    if not config:
        config = {
            "permission_mode": "default",
            "model": "claude-sonnet-4",
            "workspace_root": str(context.get("workspace_root", ".")),
        }

    if not args.strip():
        lines = ["Current configuration:"]
        for key, value in config.items():
            lines.append(f"  {key}: {value}")
        on_done("\n".join(lines))
        return

    key = args.strip()
    if key in config:
        on_done(f"{key}: {config[key]}")
    else:
        on_done(f"Unknown configuration key: {key}")


COMMAND = Command(
    name="config",
    description="Show configuration",
    aliases=["cfg"],
    handler=handle_config,
)
