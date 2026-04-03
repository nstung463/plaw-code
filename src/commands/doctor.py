from __future__ import annotations

import platform
import sys
from typing import Any, Callable

from commands.models import Command
from tools import create_default_tool_registry


def handle_doctor(
    args: str, context: dict[str, Any], on_done: Callable[[str | None], None]
) -> None:
    issues: list[str] = []

    if sys.version_info < (3, 12):
        issues.append(
            f"Python {sys.version_info.major}.{sys.version_info.minor} < 3.12"
        )
    else:
        issues.append(f"Python {sys.version_info.major}.{sys.version_info.minor} (OK)")

    try:
        import pydantic

        issues.append(f"Pydantic {pydantic.__version__} (OK)")
    except ImportError:
        issues.append("Pydantic not installed (FAIL)")

    try:
        import typer

        issues.append(f"Typer {typer.__version__} (OK)")
    except ImportError:
        issues.append("Typer not installed (FAIL)")

    try:
        from rich import __version__ as rich_version

        issues.append(f"Rich {rich_version} (OK)")
    except ImportError:
        issues.append("Rich not installed (FAIL)")

    issues.append(f"Platform: {platform.platform()}")
    issues.append(f"Architecture: {platform.machine()}")

    try:
        workspace_root = context.get("workspace_root", ".")
        registry = create_default_tool_registry(workspace_root)
        issues.append(f"Tools registered: {len(registry.list_names())}")
    except Exception as e:
        issues.append(f"Tools registry error: {e}")

    on_done("Doctor check results:\n" + "\n".join(f"  - {i}" for i in issues))


COMMAND = Command(
    name="doctor",
    description="Run system diagnostics",
    handler=handle_doctor,
)
