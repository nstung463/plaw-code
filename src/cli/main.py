from __future__ import annotations

import platform
import sys
from pathlib import Path

import typer
from cli.run_support import (
    INPUT_FORMATS,
    OUTPUT_FORMATS,
    apply_allowed_tools,
    apply_disallowed_tools,
    build_system_prompt,
    coalesce_assistant_chunks,
    print_non_text_output,
    print_text_output,
    resolve_permission_mode,
    resolve_prompt,
)
from core.app import PlawCodeApp
from dotenv import load_dotenv
from permissions.adapter import ConsoleApprovalAdapter, NoOpApprovalAdapter
from permissions.models import PermissionMode, ToolPermissionContext
from rich.console import Console
from rich.table import Table
from session.history_store import SessionHistoryStore

# Load provider keys from a local .env file when present.
load_dotenv()

app = typer.Typer(help="plaw-code Python rebuild.", invoke_without_command=True)
console = Console()


def _get_data_dir() -> Path:
    return Path.home() / ".plaw-code"

@app.callback()
def _app_callback(
    ctx: typer.Context,
    continue_session: bool = typer.Option(
        False,
        "-c",
        "--continue",
        help="Continue the most recent session in interactive mode.",
        is_eager=False,
    ),
    resume: str | None = typer.Option(
        None,
        "-r",
        "--resume",
        help="Resume a specific session by ID in interactive mode.",
        is_eager=False,
    ),
) -> None:
    """plaw-code Python rebuild."""
    if ctx.invoked_subcommand is not None:
        return
    # No subcommand — enter interactive TUI.
    from tui import run_tui

    session_id: str | None = resume
    if session_id is None and continue_session:
        session_id = SessionHistoryStore(_get_data_dir() / "sessions").latest_session_id()
        if session_id is None:
            console.print("No previous session found.", markup=False)

    run_tui(data_dir=_get_data_dir(), workspace_root=Path.cwd(), session_id=session_id)


@app.command()
def run(
    prompt_arg: str | None = typer.Argument(
        None,
        help="Prompt text (alternative to -p/--prompt).",
    ),
    prompt: str | None = typer.Option(
        None,
        "-p",
        "--prompt",
        help="Prompt text.",
    ),
    session_id: str | None = None,
    model: str | None = typer.Option(
        None,
        "--model",
        help="Override model name for the active provider.",
    ),
    output_format: str = typer.Option(
        "text",
        "--output-format",
        help="Output format: text|json|stream-json",
    ),
    input_format: str = typer.Option(
        "text",
        "--input-format",
        help="Input format: text|json|stream-json",
    ),
    max_turns: int = typer.Option(
        8,
        "--max-turns",
        min=1,
        help="Maximum agent turns.",
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose",
        help="Print runtime diagnostics.",
    ),
    permission_mode: PermissionMode | None = typer.Option(
        None,
        "--permission-mode",
        help="Override permission mode (default, acceptEdits, bypassPermissions, dontAsk, plan, auto, bubble)",
    ),
    dangerously_skip_permissions: bool = typer.Option(
        False,
        "--dangerously-skip-permissions",
        help="Skip permission prompts and force bypassPermissions mode.",
    ),
    add_dir: list[Path] = typer.Option(
        [],
        "--add-dir",
        help="Additional working directories.",
    ),
    allowed_tools: list[str] = typer.Option(
        [],
        "--allowed-tools",
        help='Allowlist tools (e.g. "Read" "Edit" "Bash(git *)").',
    ),
    disallowed_tools: list[str] = typer.Option(
        [],
        "--disallowed-tools",
        help='Denylist tools (e.g. "Bash" "file_write").',
    ),
    system_prompt: str | None = typer.Option(
        None,
        "--system-prompt",
        help="Override runtime system prompt.",
    ),
    append_system_prompt: str | None = typer.Option(
        None,
        "--append-system-prompt",
        help="Append extra instructions to the system prompt.",
    ),
    system_prompt_file: Path | None = typer.Option(
        None,
        "--system-prompt-file",
        exists=True,
        file_okay=True,
        dir_okay=False,
        readable=True,
        resolve_path=True,
        help="Path to a system prompt file.",
    ),
) -> None:
    """Run a prompt through the current provider."""
    prompt_text = resolve_prompt(prompt_arg, prompt)
    if output_format not in OUTPUT_FORMATS:
        raise typer.BadParameter("--output-format must be one of: text, json, stream-json")
    if input_format not in INPUT_FORMATS:
        raise typer.BadParameter("--input-format must be one of: text, json, stream-json")

    merged_system_prompt = build_system_prompt(
        system_prompt,
        append_system_prompt,
        system_prompt_file,
    )

    approval_adapter = (
        ConsoleApprovalAdapter() if sys.stdin.isatty() else NoOpApprovalAdapter()
    )
    runtime = PlawCodeApp(
        _get_data_dir(),
        workspace_root=Path.cwd(),
        model_name=model,
        max_turns=max_turns,
        system_prompt=merged_system_prompt,
        approval_adapter=approval_adapter,
    )

    if add_dir:
        for idx, directory in enumerate(add_dir, start=1):
            resolved = (Path.cwd() / directory).resolve()
            runtime.permission_context.additional_working_directories[
                f"cliDir{idx}"
            ] = str(resolved)

    tool_names = runtime.engine.tool_registry.list_names()
    apply_allowed_tools(runtime.permission_context, allowed_tools, tool_names)
    apply_disallowed_tools(runtime.permission_context, disallowed_tools, tool_names)

    resolved_mode = resolve_permission_mode(
        permission_mode,
        dangerously_skip_permissions,
    )
    if resolved_mode is not None:
        runtime.permission_context.mode = resolved_mode

    if verbose:
        console.print(f"provider: {type(runtime.provider).__name__}", markup=False)
        console.print(f"model: {getattr(runtime.provider, 'model_name', '<none>')}", markup=False)
        console.print(f"max_turns: {max_turns}", markup=False)
        console.print(f"permission_mode: {runtime.permission_context.mode.value}", markup=False)
        console.print(f"allowed_tools: {allowed_tools or '<all>'}", markup=False)

    resolved_session_id, messages, _handled_as_command = runtime.process_input(
        prompt_text, session_id=session_id
    )
    merged_messages = coalesce_assistant_chunks(messages)

    if output_format == "text":
        print_text_output(console, resolved_session_id, merged_messages)
        return
    print_non_text_output(console, output_format, resolved_session_id, merged_messages)


@app.command()
def history(session_id: str) -> None:
    """Print session history."""
    runtime = PlawCodeApp(_get_data_dir(), workspace_root=Path.cwd())
    messages = runtime.load_history(session_id)
    if not messages:
        raise typer.Exit(code=1)
    for message in messages:
        console.print(
            f"{message.created_at.isoformat()} {message.role}: {message.content}",
            markup=False,
        )


@app.command()
def doctor() -> None:
    """Show local runtime diagnostics."""
    table = Table(title="plaw-code Doctor")
    table.add_column("Field")
    table.add_column("Value")
    table.add_row("Python", platform.python_version())
    table.add_row("Platform", platform.platform())
    table.add_row("Data dir", str(_get_data_dir()))
    console.print(table)


@app.command("interactive")
def interactive(
    session_id: str | None = typer.Option(
        None, "--session", "-s", help="Resume a specific session"
    ),
    permission_mode: PermissionMode | None = typer.Option(
        None,
        "--permission-mode",
        help="Override permission mode (default, acceptEdits, bypassPermissions, dontAsk, plan, auto, bubble)",
    ),
    dangerously_skip_permissions: bool = typer.Option(
        False,
        "--dangerously-skip-permissions",
        help="Skip permission prompts and force bypassPermissions mode.",
    ),
) -> None:
    """Start interactive TUI mode."""
    from tui import run_tui

    resolved_mode = resolve_permission_mode(
        permission_mode,
        dangerously_skip_permissions,
    )

    run_tui(
        data_dir=_get_data_dir(),
        workspace_root=Path.cwd(),
        session_id=session_id,
        permission_context=(
            ToolPermissionContext(mode=resolved_mode)
            if resolved_mode is not None
            else None
        ),
    )


@app.command("tui")
def tui(
    session_id: str | None = typer.Option(
        None, "--session", "-s", help="Resume a specific session"
    ),
    permission_mode: PermissionMode | None = typer.Option(
        None,
        "--permission-mode",
        help="Override permission mode (default, acceptEdits, bypassPermissions, dontAsk, plan, auto, bubble)",
    ),
    dangerously_skip_permissions: bool = typer.Option(
        False,
        "--dangerously-skip-permissions",
        help="Skip permission prompts and force bypassPermissions mode.",
    ),
) -> None:
    """Start interactive TUI mode (alias for interactive)."""
    from tui import run_tui

    resolved_mode = resolve_permission_mode(
        permission_mode,
        dangerously_skip_permissions,
    )

    run_tui(
        data_dir=_get_data_dir(),
        workspace_root=Path.cwd(),
        session_id=session_id,
        permission_context=(
            ToolPermissionContext(mode=resolved_mode)
            if resolved_mode is not None
            else None
        ),
    )


def main() -> None:
    app()


if __name__ == "__main__":
    main()
