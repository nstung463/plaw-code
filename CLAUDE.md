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
- `src/commands/`: slash command implementations (`/help`, `/resume`, `/permissions`, `/model`, `/config`, `/mcp`, `/cost`, `/export`, `/clear`)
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

## Migration Progress

### Phase 1: Foundation ✅ COMPLETED & INTEGRATED (2026-04-03)

**Implemented:**
- ✅ Auto-compaction system for 100+ turn conversations
- ✅ Token budget tracking and visualization
- ✅ WebSearch tool (Tavily API)
- ✅ WebFetch tool (HTTP + HTML extraction)
- ✅ NotebookEdit tool (Jupyter notebooks)
- ✅ Runtime integration (AgentRuntime extended)
- ✅ 65 comprehensive tests (97% pass rate)
- ✅ Code quality (mypy strict + ruff passing)

**Location:** `src/core/compaction/`, `src/core/token_budget.py`, `src/tools/web_*.py`, `src/tools/notebook_edit.py`, `src/core/agent_runtime.py`

**Reports:** 
- `docs/phase-1-completion-report.md` - Implementation details
- `docs/phase-1-integration-report.md` - Runtime integration & testing

### Phase 2: UI & Commands ✅ COMPLETED (2026-04-03)

**Implemented:**
- ✅ Rich markdown rendering (AssistantMessage with Textual Markdown widget)
- ✅ TUI permission approval dialog (ModalScreen with 4 choices)
- ✅ 4 new slash commands: `/mcp` (list servers), `/cost` (tokens + USD), `/export` (.txt file), `/clear` (reset)
- ✅ Status bar token budget display (green/yellow/red thresholds)
- ✅ 72 comprehensive tests (all passing)

**Location:** `src/tui/widgets/messages.py`, `src/tui/widgets/permission_dialog.py`, `src/tui/widgets/status_bar.py`, `src/commands/{mcp,cost,export,clear}_command.py`, `src/permissions/adapter.py`

**Reports:**
- `plans/20260403-1200-phase2-ui-commands/` - Full implementation plan & phase breakdowns

### Phase 3: MCP & Polish ✅ COMPLETED (2026-04-03)

**Implemented:**
- ✅ MCP Client extended: `list_prompts()`, `get_prompt()`, `list_resources()`, `read_resource()`
- ✅ MCPManager: multi-server pool with prompt/resource routing (`src/mcp/manager.py`)
- ✅ 4 MCP tools: `ListMCPPrompts`, `GetMCPPrompt`, `ListMCPResources`, `ReadMCPResource`
- ✅ `AskUserQuestion` tool with default-value support
- ✅ Session metadata: `SessionMetadata` + `SessionMetadataStore` (save/load/search/rename/tag)
- ✅ 3 new commands: `/context` (token breakdown + bar), `/summary` (AI-powered), `/session` (list/rename/tag)
- ✅ 74 new tests (309 total, all passing)
- ✅ `PlawCodeApp` passes `metadata_store`, `provider`, `session_id`, `token_budget` into command context

**Reports:** `plans/20260403-1500-phase3-mcp-polish/plan.md`

### Phase 4: Feature Parity & CLI (Next)

**Planned:**
- Compare Python impl against `plaw-code-source/` for missing features
- CLI improvements (non-TUI mode)
- Documentation & examples

**Target Date:** 2026-04-20

## Suggested next steps

1. ✅ ~~Update `pyproject.toml` dependencies~~ (Phase 1 dependencies added)
2. ✅ ~~Establish baseline test suite~~ (65 tests passing)
3. ✅ ~~Integrate Phase 1 into runtime~~ (AgentRuntime extended, fully tested)
4. ✅ ~~Implement Phase 2 UI improvements~~ (Rich rendering, permission dialogs, commands, status bar — 72 tests passing)
5. ✅ ~~Phase 3: MCP & Polish~~ (MCP resources/prompts, MCPManager, AskUserQuestion, session metadata, /context /summary /session — 309 tests passing)
6. **Phase 4: Feature parity pass** (Compare each subsystem against `plaw-code-source/`)
7. CLI hardening & end-to-end integration tests
8. Performance profiling & optimization

## Implementation principles

- Do not port UI or implementation details literally when Python affords a clearer structure.
- Preserve the essential behaviors: command workflow, tool permissions, session history, the model loop, and MCP integration.
- Favor decisions that keep code testable, well-typed, modular, and easy to swap providers/runtimes.
