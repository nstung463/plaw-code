from __future__ import annotations

from pathlib import Path


MAX_TOOL_OUTPUT_CHARS = 8_000


def resolve_workspace_path(workspace_root: Path, raw_path: str) -> Path:
    candidate = Path(raw_path)
    if not candidate.is_absolute():
        candidate = workspace_root / candidate
    resolved = candidate.resolve()
    workspace_resolved = workspace_root.resolve()
    try:
        resolved.relative_to(workspace_resolved)
    except ValueError as exc:
        raise ValueError(f"Path escapes workspace: {raw_path}") from exc
    return resolved


def truncate_output(content: str, *, limit: int = MAX_TOOL_OUTPUT_CHARS) -> tuple[str, bool]:
    if len(content) <= limit:
        return content, False
    suffix = "\n... [truncated]"
    allowed = max(0, limit - len(suffix))
    return f"{content[:allowed]}{suffix}", True
