# plaw-code Python Migration

## Project goals

This repository captures the migration/rebuild of plaw-code from the leaked TypeScript sources under `plaw-code-source/` into a Python architecture.

- Reference source: `plaw-code-source/`
- Current implementation: `src/` and `tests/`
- Stack: Python 3.12 + LangGraph/LangChain + Typer + Textual

## Python architecture snapshot

The Python tree already contains:

- `src/cli/`: Typer-based CLI entry point
- `src/core/`: `PlawCodeApp`, `QueryEngine`, query loop, runtime orchestration
- `src/tools/`: shell, file read/write/edit, glob, and grep tools
- `src/commands/`: slash command implementations (`/help`, `/resume`, `/permissions`, `/model`, `/config`)
- `src/permissions/`: rule models and approval adapters
- `src/mcp/`: MCP client, config, and tool bridge
- `src/agents/`: sub-agent definitions and runner
- `src/tui/`: Textual UI components
- `src/session/`: session history storage
- `src/providers/`: Anthropic, OpenAI, Gemini, OpenRouter, Ollama, Azure, and Echo fallback

## Mapping reference to Python

The current mapping is conceptual rather than a literal port:

- `plaw-code-source/main.tsx` → `src/cli/main.py` + `src/core/app.py`
- `plaw-code-source/query.ts` + `QueryEngine.ts` → `src/core/query_loop.py`, `src/core/query_engine.py`, `src/core/agent_runtime.py`
- `plaw-code-source/tools*.ts` → `src/tools/`
- `plaw-code-source/commands*.ts` → `src/commands/`
- `plaw-code-source/history.ts` → `src/session/history_store.py`
- `plaw-code-source/screens/`, `components/`, `ink/` → `src/tui/`
- `plaw-code-source/plugins/`, `bridge/`, `server/` → `src/mcp/`, `src/agents/`

## Reference documents

- `SOURCE_CODE_DOCUMENTATION.md`: reverse-engineering notes on the TS source
- `SOURCE_CODE_DOCUMENTATION_AI.md`: AI-assisted supplementary notes

## Operational reminders

- The previous `README.md` was empty; this file now records the repo’s intent.
- `pyproject.toml` still references `python/src` and `python/tests`, yet the actual code lives under `src/` and `tests/`.
- Synchronize those packaging/test paths before publishing or CI.

## Suggested next steps

1. Update `pyproject.toml` so scripts, packaging targets, and pytest paths point at `src/`/`tests/`.
2. Establish a baseline green test suite for the core subsystems.
3. Compare each subsystem against `plaw-code-source/` in order: command routing, query/tool loop, permissions, MCP, TUI.
4. Document feature parity gaps between the TypeScript sources and this Python implementation.

## Implementation principles

- Do not port UI or implementation details literally when Python affords a clearer structure.
- Preserve the essential behaviors: command workflow, tool permissions, session history, the model loop, and MCP integration.
- Favor decisions that keep code testable, well-typed, modular, and easy to swap providers/runtimes.
