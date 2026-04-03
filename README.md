# plaw-code

Build your own AI coding agent in Python.

### A clean-room, hackable AI coding agent framework for people who want to open the black box.

[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-3776AB.svg)](https://www.python.org/)
[![Tests](https://img.shields.io/badge/tests-pytest-0A9EDC.svg)](./tests)
[![Type Safety](https://img.shields.io/badge/types-mypy%20strict-2F74C0.svg)](./pyproject.toml)
[![Lint](https://img.shields.io/badge/lint-ruff-46A6F7.svg)](./pyproject.toml)

Build your own AI coding agent in Python.

Watch it think in loops. Control every tool call. Understand every step.

If you are serious about AI coding systems, this is the Python codebase to fork.
Star it now, audit it later. You will want this in your toolbox. 

This is not a toy wrapper. It is an agent framework with an explicit runtime loop, tool orchestration, and extension points you can actually reason about.

## 🚧 Early Stage

This project is under active development.

Core architecture is in place, but many features are still evolving and may change rapidly.

Expect rough edges — but also rapid progress.

If you're interested in AI coding agents, this is the best time to explore, experiment, and contribute.

## Why This Project Exists

Modern AI coding systems are powerful, but many are hard to inspect, modify, or self-host in a developer-friendly way.

This project exists to provide a clean-room implementation inspired by modern AI coding systems, with a strong focus on:

- learning how production-grade coding agents are built
- making agent behavior inspectable and testable
- giving developers an open, hackable alternative in Python

## Features

- Explicit agent loop with runtime orchestration
- Tool calling (shell, file edits, web, notebooks)
- Agent-first architecture, not a thin CLI wrapper
- Permission layer for controlled tool execution
- MCP integration for external tools/prompts/resources
- Extensible provider layer (Anthropic, OpenAI, Gemini, OpenRouter, Ollama, Azure)
- Session history + metadata for resume, tagging, and summaries
- Textual TUI + CLI commands for interactive and scripted workflows
- Strong quality gates (pytest, ruff, mypy strict)

## What Makes This Different

- Not a wrapper: exposes the full agent loop
- Not a black box: every decision is inspectable
- Not locked-in: bring your own model, tools, and workflows

This is a framework you can understand, not just use.

## Architecture

```text
User Prompt
	|
	v
PlawCodeApp
	|
	v
QueryEngine / QueryLoop
	|
	+--> Tool Orchestrator --> Tool Runtime (shell/file/search/web/notebook/MCP)
	|
	+--> Permission Adapter (approve/deny/ask)
	|
	+--> Provider Adapter (LLM backend)
	|
	+--> Session Store + Metadata (history, resume, context)
	|
	v
Final Response
```

Core mental model:

- Agent loop: Plan, call tools, observe outputs, continue until done
- Tools: First-class capabilities with typed inputs/outputs
- Memory: Conversation history + session metadata for continuity

## Quick Start

### 1. Install

```bash
git clone <your-fork-url>
cd plaw-code
uv sync
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
```

### 2. Configure model keys

Create a `.env` in the project root (for example, `ANTHROPIC_API_KEY=...` or other provider keys).

### 3. Run

```bash
# Health check
uv run plaw-code doctor

# Single prompt mode
uv run plaw-code run "Explain this repository architecture in plain English"

# Interactive TUI mode
uv run plaw-code interactive
```

## Examples

### 1. Debug a failing test

```bash
uv run plaw-code run "Find and fix the failing test in test_query_engine_retry.py"
```

### 2. Generate project files

```bash
uv run plaw-code run "Create a CONTRIBUTING.md with setup, lint, test, and PR guidelines"
```

### 3. Refactor a module safely

```bash
uv run plaw-code run "Refactor src/tools to reduce duplication, then run tests for impacted files"
```

### 4. Verbose CLI run (with custom system prompt)

```bash
uv run plaw-code run -p "Who are you, list all files 'docs' folder" --dangerously-skip-permissions --verbose --system-prompt "Your name is plaw code"
```

Example output:

![CLI verbose output](assets/code-cli.png)

## Design Principles

- Clean-room implementation: Independent build, inspired by modern agent systems
- Simplicity over magic: Explicit loops and clear boundaries
- Hackability first: You can swap providers, tools, and adapters without fighting the framework
- Transparency by default: Behavior should be readable, traceable, and testable

## Contributing

Contributions are welcome from AI engineers, framework tinkerers, and open-source hackers.

- Open an issue for bugs, architecture ideas, or missing capabilities
- Send a PR with tests for behavior changes
- Improve docs and examples to make onboarding faster

If you are building agents in public, this project is built for you.

## Disclaimer

This project is an independent, clean-room implementation inspired by modern AI coding systems.

It is not affiliated with, endorsed by, or associated with Anthropic or Claude Code.

## Thanks

Thanks to the AI agents that helped ship this project in one intense day of coding: Codex, Claude Code, Cursor, Copilot, and Perplexity.
