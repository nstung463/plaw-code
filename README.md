# plaw-code

A minimal, hackable AI coding agent in Python — built from scratch to help
developers understand how AI coding agents actually work.

---

## What is it?

**plaw-code** is a lightweight agentic framework that demonstrates the core
loop behind modern coding assistants:

```
user input → model → [tool call → tool result]* → final reply
```

It is deliberately small so every part is easy to read, modify, and extend.

---

## Features

| Feature | Description |
|---|---|
| **Agent loop** | Clean agentic loop: user → model → tools → model → … → answer |
| **Pluggable tools** | Add any tool by subclassing `Tool` |
| **Built-in tools** | `read_file`, `write_file`, `edit_file`, `run_shell` |
| **Conversation memory** | Full message history passed on every API call |
| **CLI** | Interactive REPL via the `plaw` command |
| **Hackable** | ~500 lines of Python, no magic |

---

## Project structure

```
plaw-code/
├── plaw/
│   ├── __init__.py       # Public API
│   ├── agent.py          # Core agent loop
│   ├── memory.py         # Conversation memory
│   ├── cli.py            # CLI entry point
│   └── tools/
│       ├── __init__.py   # Tool registry helpers
│       ├── base.py       # Abstract Tool base class
│       ├── file_edit.py  # read_file / write_file / edit_file
│       └── shell.py      # run_shell
├── examples/
│   └── demo.py           # Runnable demo (no API key required)
├── tests/
│   ├── test_agent.py
│   ├── test_memory.py
│   └── test_tools.py
├── pyproject.toml
└── requirements.txt
```

---

## Quick start

### 1 — Install

```bash
pip install -e ".[dev]"
# or just:
pip install -r requirements.txt
```

### 2 — Run the demo (no API key needed)

```bash
python examples/demo.py
```

The demo uses a scripted mock client to show the tool-call loop without
hitting any real API.

### 3 — Interactive CLI

```bash
export OPENAI_API_KEY="sk-..."
plaw
```

```
plaw-code  (model: gpt-4o)
Tools: read_file, write_file, edit_file, run_shell
Type /help for commands or /quit to exit.

you> Write a Python script that prints the Fibonacci sequence and run it.
  ⚙  write_file  {"path": "fib.py", ...}
  ✓  write_file  Successfully wrote 123 characters to fib.py.
  ⚙  run_shell  {"command": "python fib.py"}
  ✓  run_shell  0 1 1 2 3 5 8 13 ...
agent> Done! I wrote fib.py and ran it. The output is: 0 1 1 2 3 5 8 13 ...
```

#### CLI options

| Flag | Default | Description |
|---|---|---|
| `--model MODEL` | `gpt-4o` | Any OpenAI-compatible model name |
| `--no-tools` | off | Disable tools (plain chat mode) |
| `--system TEXT` | built-in | Override the system prompt |

#### REPL commands

| Command | Description |
|---|---|
| `/help` | Show help |
| `/tools` | List available tools |
| `/reset` | Clear conversation history |
| `/quit` | Exit |

#### Environment variables

| Variable | Purpose |
|---|---|
| `OPENAI_API_KEY` | **Required.** Your API key. |
| `OPENAI_BASE_URL` | Optional. Override the API endpoint (e.g. for local models). |
| `PLAW_MODEL` | Optional. Default model name (overridden by `--model`). |

---

## Adding a custom tool

```python
from plaw.tools.base import Tool

class SearchWebTool(Tool):
    name = "search_web"
    description = "Search the web and return the top results."
    parameters = {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Search query"},
        },
        "required": ["query"],
    }

    def run(self, query: str) -> str:
        # Your implementation here
        return f"Results for: {query}"
```

Register it when building the agent:

```python
from plaw.agent import Agent
import openai

agent = Agent(
    client=openai.OpenAI(),
    model="gpt-4o",
    tools=[SearchWebTool()],
)
reply = agent.chat("Search for Python async tutorials")
print(reply)
```

---

## Running tests

```bash
pip install -r requirements-dev.txt
pytest
```

---

## How it works

1. **`Memory`** — a list of OpenAI-style message dicts.  Every message
   (`user`, `assistant`, `tool`) is appended and the full list is sent on
   each API call so the model has complete context.

2. **`Agent.chat()`** — the agentic loop:
   - Adds the user message to memory.
   - Calls the model with the current messages and tool schemas.
   - If the model returns tool calls, executes them, appends results, and
     loops back to the model.
   - When the model returns plain text (no tool calls), returns it.

3. **`Tool`** — subclass with `name`, `description`, `parameters` (JSON
   Schema), and a `run(**kwargs) -> str` method.  The agent converts each
   tool into an OpenAI function-calling schema automatically.

4. **`CLI`** — a simple `input()` REPL that wires callbacks to print tool
   calls/results, and exposes `/help`, `/tools`, `/reset`, `/quit`.

---

## License

MIT
