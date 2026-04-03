# plaw-code CLI Usage Guide

This guide provides a complete, practical reference for using the plaw-code CLI, with lookup tables and copy-paste examples.

## Table of Contents

- Command overview
- Environment setup
- Core command table
- Advanced `run` options table
- Recommended workflows
- Troubleshooting

## Command Overview

The CLI currently supports these primary command groups:

- Environment diagnostics: `doctor`
- One-shot prompt execution: `run`
- Interactive UI mode: `interactive`, `tui`
- Session history output: `history`
- Session resume/continue through root callback options: `--resume`, `--continue`

## Environment Setup

```powershell
uv sync
uv run plaw-code doctor
```

## Core Command Table

| 🧩 Syntax | ⚙️ Purpose | 💡 Example |
|---|---|---|
| `uv run plaw-code doctor` | Check local runtime info: Python, platform, data directory | `uv run plaw-code doctor` |
| `uv run plaw-code run -p "<prompt>"` | Run a single prompt and return output | `uv run plaw-code run -p "hello"` |
| `uv run plaw-code history <session_id>` | Print full history for a session | `uv run plaw-code history 2026-04-03-abc123` |
| `uv run plaw-code interactive` | Start interactive TUI mode | `uv run plaw-code interactive` |
| `uv run plaw-code tui` | Alias for interactive mode | `uv run plaw-code tui` |
| `uv run plaw-code --continue` | Open TUI and continue the most recent session | `uv run plaw-code --continue` |
| `uv run plaw-code --resume <session_id>` | Open TUI and resume a specific session | `uv run plaw-code --resume 2026-04-03-abc123` |

## Advanced `run` Options Table

| 🧩 Syntax | ⚙️ Purpose | 💡 Example |
|---|---|---|
| `--output-format text|json|stream-json` | Choose output format | `uv run plaw-code run -p "/help" --output-format json` |
| `--input-format text|json|stream-json` | Specify input format | `uv run plaw-code run -p "hello" --input-format text` |
| `--max-turns <n>` | Limit number of agent turns | `uv run plaw-code run -p "summarize" --max-turns 4` |
| `--model <name>` | Override model for active provider | `uv run plaw-code run -p "hi" --model openai/gpt-4.1-mini` |
| `--verbose` | Print runtime diagnostics during execution | `uv run plaw-code run -p "status" --verbose` |
| `--permission-mode <mode>` | Manually set permission mode | `uv run plaw-code run -p "scan" --permission-mode bypassPermissions` |
| `--dangerously-skip-permissions` | Skip permission prompts and force `bypassPermissions` mode | `uv run plaw-code run -p "list files" --dangerously-skip-permissions` |
| `--allowed-tools <tool...>` | Restrict execution to allowlisted tools | `uv run plaw-code run -p "read file" --allowed-tools "Read" "Grep"` |
| `--disallowed-tools <tool...>` | Block denylisted tools | `uv run plaw-code run -p "do work" --disallowed-tools "Bash"` |
| `--add-dir <path>` | Add additional working directory | `uv run plaw-code run -p "scan sibling" --add-dir ..\\another-folder` |
| `--system-prompt "..."` | Override system prompt | `uv run plaw-code run -p "who are you" --system-prompt "You are strict."` |
| `--append-system-prompt "..."` | Append extra instructions to the current system prompt | `uv run plaw-code run -p "answer" --append-system-prompt "Use Vietnamese."` |
| `--system-prompt-file <file>` | Load system prompt from file | `uv run plaw-code run -p "answer" --system-prompt-file .\\system_prompt.txt` |
| `--session-id <id>` | Continue a specific session in `run` mode | `uv run plaw-code run -p "continue" --session-id 2026-04-03-abc123` |

## Important Permission Rules

- `--dangerously-skip-permissions` has higher priority. When enabled, effective mode becomes `bypassPermissions`.
- `--permission-mode` is still useful when you want to test other modes without using skip.

## Recommended Workflows

### 1) Quick smoke test (5 commands)

```powershell
uv run plaw-code doctor
uv run plaw-code run -p "/help" --output-format json --dangerously-skip-permissions
uv run plaw-code run -p "hello" --dangerously-skip-permissions
uv run plaw-code run -p "hello" --output-format stream-json --dangerously-skip-permissions
uv run plaw-code history <session_id>
```

### 2) Daily workflow

```powershell
uv run plaw-code --continue
# or
uv run plaw-code interactive --dangerously-skip-permissions
```

### 3) Debug tool permission behavior

```powershell
uv run plaw-code run -p "read and edit" --allowed-tools "Read" "Edit" --verbose
uv run plaw-code run -p "run shell" --disallowed-tools "Bash" --verbose
```

## Troubleshooting

| Symptom | Common Cause | Resolution |
|---|---|---|
| `Unknown --allowed-tools values` | Tool names do not match after alias mapping | Use valid names from help or supported aliases (`Read`, `Edit`, `Bash`, `Grep`, `Glob`) |
| `--output-format must be one of...` | Invalid output format value | Use one of: `text`, `json`, `stream-json` |
| No session found with `--continue` | No prior session history exists | Run `run` or `interactive` first to create a session |
| Permission prompts appear repeatedly | Bypass is not enabled or policy is in ask mode | Use `--dangerously-skip-permissions` for automation tests |

## Best Practices

- Run `doctor` before debugging provider or model issues.
- For automation/integration scripts, prefer `--output-format json` or `stream-json`.
- Use `--dangerously-skip-permissions` only in trusted environments.
- For long prompts, always set `--max-turns` to avoid excessive loops.
