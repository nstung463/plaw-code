# Phase 03 — New Commands: /mcp, /cost, /export, /clear

## Context Links
- [Parent plan](plan.md)
- [Phase 02](phase-02-permission-dialog.md) — TUIApprovalAdapter (needed by /mcp)
- Source: `src/commands/factory.py`
- Source: `src/tui/tui_commands.py`
- Source: `src/mcp/client.py` — MCPConnectionManager
- Source: `src/core/token_budget.py` — TokenBudget, TokenBudgetTracker
- Source: `src/session/history_store.py` — SessionHistoryStore
- TS ref: `plaw-code-source/commands/mcp/mcp.tsx`
- TS ref: `plaw-code-source/commands/cost/cost.ts`
- TS ref: `plaw-code-source/commands/export/export.tsx`
- TS ref: `plaw-code-source/commands/clear/clear.ts`

## Overview

| Field | Value |
|-------|-------|
| Date | 2026-04-03 |
| Priority | High |
| Status | ⬜ Pending |
| Depends on | Phase 02 |

Implements 4 new slash commands + wires them into TUI command handler and command registry.

## Key Insights

- **Pattern**: each command is a `COMMAND = Command(...)` singleton in its own file, registered in `factory.py` — follow existing pattern exactly.
- **TUI wiring**: `tui_commands.py` CommandHandler has individual `handle_*` methods called by `tui_input_processor.py` — add 4 new handlers.
- **`/mcp`**: MCPConnectionManager lives in `PlawCodeApp` — need to expose it via `app.mcp_manager` or read from `_app`.
- **`/cost`**: TokenBudgetTracker lives in AgentRuntime, accessed via `PlawCodeApp.engine` — need to check if exposed.
- **`/export`**: SessionHistoryStore.load(session_id) → list[Message] — render each to plain text.
- **`/clear`**: TUI already has `action_clear()` removing children — `/clear` command should call same action + reset session state.

## Architecture

### /mcp

```
CommandHandler.handle_mcp(command, mount_system, mount_error)
  parse subcommand: list | enable <name> | disable <name> | reconnect <name>
  read self._app._mcp_manager (or expose via property)
  list_connections() → dict of server states
  format table → mount_system(table)
```

Subcommands:
- `/mcp` or `/mcp list` → table of servers: name | status | tools count
- `/mcp enable <name>` → mark server enabled in config, reconnect
- `/mcp disable <name>` → mark server disabled
- `/mcp reconnect <name>` → disconnect + reconnect

### /cost

```
CommandHandler.handle_cost(mount_system)
  budget = self._app.engine.token_budget_tracker.get_current_budget()
  if not budget: mount_system("No token data yet.")
  else: format + mount_system(cost_table)
```

**Model pricing table** (hardcoded, USD per million tokens):
```python
PRICING = {
    "claude-opus-4":     {"input": 15.0, "output": 75.0},
    "claude-sonnet-4":   {"input": 3.0,  "output": 15.0},
    "claude-haiku-4":    {"input": 0.8,  "output": 4.0},
    # fallback
    "default":           {"input": 3.0,  "output": 15.0},
}
```

Output format:
```
Token Usage:
  Input tokens:  12,345
  Output tokens:  4,567
  Total tokens:  16,912
  Context window: 200,000 (8.5%)

Estimated cost (claude-sonnet-4):
  Input:  $0.037
  Output: $0.069
  Total:  $0.106
```

### /export

```
CommandHandler.handle_export(mount_system, mount_error)
  if not self._session_id: mount_error("No active session.")
  messages = self._app.history.load(self._session_id)
  filename = f"claude-export-{datetime.now():%Y-%m-%d-%H%M}.txt"
  write to cwd / filename
  mount_system(f"Exported {len(messages)} messages to {filename}")
```

Plain text format:
```
=== plaw-code Export ===
Session: {session_id}
Date: {datetime}

[User]
{content}

[Assistant]
{content}
```

### /clear

```
CommandHandler.handle_clear(clear_messages_callback, mount_system)
  clear_messages_callback()          # removes all widgets from #messages
  self._session_id = None            # reset session ref
  self._app.history reset (noop — don't delete files, just start fresh)
  mount_system("Conversation cleared.")
```

Note: `tui_app.py` already has `action_clear()` — `/clear` command calls the same logic via callback injection.

## Related Code Files

| File | Action | Change |
|------|--------|--------|
| `src/commands/mcp_command.py` | Create | COMMAND singleton |
| `src/commands/cost_command.py` | Create | COMMAND singleton |
| `src/commands/export_command.py` | Create | COMMAND singleton |
| `src/commands/clear_command.py` | Create | COMMAND singleton |
| `src/commands/factory.py` | Modify | Register 4 new commands |
| `src/tui/tui_commands.py` | Modify | Add 4 handle_* methods |
| `src/tui/tui_input_processor.py` | Modify | Route /mcp /cost /export /clear to handlers |
| `src/core/app.py` | Modify | Expose `mcp_manager` + `token_budget_tracker` properties |

## Implementation Steps

### Step 1 — Expose properties on PlawCodeApp

Read `src/core/app.py` and add:
```python
@property
def mcp_manager(self):
    return self._mcp_manager  # or however it's stored

@property  
def token_budget_tracker(self):
    return self.engine.budget_tracker  # check actual attribute name
```

### Step 2 — Create command files

Each file follows the pattern of `src/commands/help.py`:
```python
# src/commands/mcp_command.py
from commands.models import Command, CommandType

COMMAND = Command(
    name="mcp",
    type=CommandType.BUILTIN,
    description="Manage MCP servers. Usage: /mcp [list|enable|disable|reconnect] [name]",
)
```
(Same pattern for cost, export, clear)

### Step 3 — Register in factory.py

```python
from commands.mcp_command import COMMAND as mcp_command
from commands.cost_command import COMMAND as cost_command
from commands.export_command import COMMAND as export_command
from commands.clear_command import COMMAND as clear_command

# in create_default_registry():
registry.register(mcp_command)
registry.register(cost_command)
registry.register(export_command)
registry.register(clear_command)
```

### Step 4 — Add handlers to tui_commands.py

Add `handle_mcp`, `handle_cost`, `handle_export`, `handle_clear` methods to `CommandHandler`.  
Each method accepts mount_system/mount_error callbacks (matching existing pattern).

`handle_clear` additionally needs a `clear_messages` callback (callable with no args) passed from tui_app.

### Step 5 — Wire in tui_input_processor.py

Read `src/tui/tui_input_processor.py` — add routing for `/mcp`, `/cost`, `/export`, `/clear` alongside existing `/help`, `/resume`, `/model`, `/doctor`.

### Step 6 — Update tui_app.py

Pass `clear_messages` callback when constructing the input processor or when routing clear command.

## Todo List

- [ ] Read `src/core/app.py` to find mcp_manager and token_budget_tracker attributes
- [ ] Expose `mcp_manager` and `token_budget_tracker` properties on PlawCodeApp
- [ ] Create `src/commands/mcp_command.py`
- [ ] Create `src/commands/cost_command.py`
- [ ] Create `src/commands/export_command.py`
- [ ] Create `src/commands/clear_command.py`
- [ ] Register all 4 in `factory.py`
- [ ] Add `handle_mcp` to `tui_commands.py`
- [ ] Add `handle_cost` to `tui_commands.py` (with PRICING table)
- [ ] Add `handle_export` to `tui_commands.py`
- [ ] Add `handle_clear` to `tui_commands.py`
- [ ] Wire routing in `tui_input_processor.py`
- [ ] Pass `clear_messages` callback in `tui_app.py`

## Success Criteria

- `/mcp` lists all configured MCP servers with status
- `/cost` shows token counts + USD estimate when session has messages
- `/export` creates `.txt` file in cwd with conversation content
- `/clear` removes all message widgets + resets session_id
- All 4 commands appear in `/help` output

## Risk Assessment

| Risk | Likelihood | Mitigation |
|------|-----------|------------|
| `mcp_manager` not stored on PlawCodeApp | Medium | Read app.py first; add if missing |
| `token_budget_tracker` not accessible from engine | Medium | Check AgentRuntime attrs; add property |
| `/export` with no session_id | High | Guard + error message |
| `/clear` callback threading with Textual | Low | Already proven pattern from `action_clear()` |

## Security Considerations

- `/export` writes to cwd — no path traversal risk (filename is fixed format)
- Cost estimates are approximations — display disclaimer "Estimated"
- MCP enable/disable changes in-memory only (no config file write in this phase)

## Next Steps

→ Phase 04 (status bar) uses same token budget data
