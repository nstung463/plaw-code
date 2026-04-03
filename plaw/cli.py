"""Command-line interface for plaw-code.

Usage
-----
    plaw [--model MODEL] [--no-tools]

Environment variables
---------------------
    OPENAI_API_KEY   Required — your OpenAI API key.
    OPENAI_BASE_URL  Optional — override the API base URL (e.g. for local models).

Commands available inside the REPL
-----------------------------------
    /help    Show this help.
    /tools   List registered tools.
    /reset   Clear conversation history.
    /quit    Exit the agent.
"""

from __future__ import annotations

import argparse
import os
import sys

try:
    import openai
except ImportError:  # pragma: no cover
    print("Error: openai package not installed.  Run: pip install openai", file=sys.stderr)
    sys.exit(1)

from plaw.agent import Agent
from plaw.tools import default_tools


# ANSI colour helpers (disabled on non-TTY terminals)
def _supports_colour() -> bool:
    return hasattr(sys.stdout, "isatty") and sys.stdout.isatty()


def _c(text: str, code: str) -> str:
    if _supports_colour():
        return f"\033[{code}m{text}\033[0m"
    return text


def _bold(text: str) -> str:
    return _c(text, "1")


def _green(text: str) -> str:
    return _c(text, "32")


def _yellow(text: str) -> str:
    return _c(text, "33")


def _cyan(text: str) -> str:
    return _c(text, "36")


def _red(text: str) -> str:
    return _c(text, "31")


# ---------------------------------------------------------------------------
# REPL helpers
# ---------------------------------------------------------------------------

_HELP_TEXT = """\
{bold}plaw-code — AI Coding Agent{reset}

{bold}REPL commands:{reset}
  /help    Show this help message
  /tools   List available tools
  /reset   Clear conversation history (keeps system prompt)
  /quit    Exit  (also: Ctrl-D or Ctrl-C)

{bold}Tips:{reset}
  • Just type naturally — the agent will decide when to use tools.
  • The agent can read/write files and run shell commands.
  • Set OPENAI_BASE_URL to point at a local OpenAI-compatible server.
"""


def _print_help() -> None:
    print(
        _HELP_TEXT.format(
            bold="\033[1m" if _supports_colour() else "",
            reset="\033[0m" if _supports_colour() else "",
        )
    )


def _print_tool_call(name: str, args: dict) -> None:
    import json

    print(_yellow(f"  ⚙  {name}") + "  " + _cyan(json.dumps(args, ensure_ascii=False)))


def _print_tool_result(name: str, result: str) -> None:
    # Show at most the first 400 chars of the result inline
    preview = result[:400] + ("…" if len(result) > 400 else "")
    print(_green(f"  ✓  {name}") + "  " + preview)


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="plaw",
        description="plaw-code: a minimal AI coding agent.",
    )
    parser.add_argument(
        "--model",
        default=os.environ.get("PLAW_MODEL", "gpt-4o"),
        help="OpenAI model to use (default: gpt-4o, or $PLAW_MODEL).",
    )
    parser.add_argument(
        "--no-tools",
        action="store_true",
        help="Disable all built-in tools (plain chat mode).",
    )
    parser.add_argument(
        "--system",
        default=None,
        help="Override the default system prompt.",
    )
    args = parser.parse_args(argv)

    # Validate API key early
    api_key = os.environ.get("OPENAI_API_KEY", "")
    if not api_key:
        print(
            _red("Error: OPENAI_API_KEY environment variable is not set."),
            file=sys.stderr,
        )
        sys.exit(1)

    base_url = os.environ.get("OPENAI_BASE_URL")
    client = openai.OpenAI(api_key=api_key, base_url=base_url or None)

    tools = [] if args.no_tools else default_tools()

    agent = Agent(
        client=client,
        model=args.model,
        tools=tools,
        system_prompt=args.system,
        on_tool_call=_print_tool_call,
        on_tool_result=_print_tool_result,
    )

    print(_bold(f"\nplaw-code  (model: {args.model})"))
    if tools:
        tool_names = ", ".join(t.name for t in tools)
        print(f"Tools: {_cyan(tool_names)}")
    else:
        print("Tools: (none — plain chat mode)")
    print('Type /help for commands or /quit to exit.\n')

    while True:
        try:
            user_input = input(_bold("you> ")).strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not user_input:
            continue

        # Built-in REPL commands
        if user_input.startswith("/"):
            command = user_input.split()[0].lower()
            if command in ("/quit", "/exit", "/q"):
                print("Goodbye!")
                break
            elif command == "/help":
                _print_help()
                continue
            elif command == "/tools":
                if agent.tools:
                    print(_bold("Available tools:"))
                    for name, tool in agent.tools.items():
                        print(f"  {_cyan(name)}: {tool.description[:80]}")
                else:
                    print("No tools registered.")
                continue
            elif command == "/reset":
                agent.reset()
                print("Conversation history cleared.")
                continue
            else:
                print(f"Unknown command: {command}  (type /help for help)")
                continue

        # Regular message — send to agent
        print()  # blank line before response
        try:
            reply = agent.chat(user_input)
            print(_bold("agent>"), reply)
        except openai.AuthenticationError:
            print(_red("Error: invalid API key."), file=sys.stderr)
        except openai.RateLimitError:
            print(_red("Error: rate limit exceeded.  Please wait and try again."), file=sys.stderr)
        except openai.APIConnectionError as exc:
            print(_red(f"Error: could not connect to API: {exc}"), file=sys.stderr)
        except Exception as exc:  # noqa: BLE001
            print(_red(f"Unexpected error: {exc}"), file=sys.stderr)
        print()  # blank line after response


if __name__ == "__main__":
    main()
