# Phase 02 — TUI Permission Approval Dialog

## Context Links
- [Parent plan](plan.md)
- Source: `src/permissions/adapter.py`
- Source: `src/tui/tui_app.py`
- TS ref: `plaw-code-source/components/permissions/PermissionDialog.tsx`
- TS ref: `plaw-code-source/components/permissions/BashPermissionRequest.tsx`

## Overview

| Field | Value |
|-------|-------|
| Date | 2026-04-03 |
| Priority | High |
| Status | ⬜ Pending |
| Depends on | None |

Current `ConsoleApprovalAdapter` blocks the process thread with `input()`.  
In TUI mode this freezes the Textual event loop.  
Goal: Textual `ModalScreen` that suspends the query, shows dialog, resumes on user choice.

## Key Insights

- Textual's `app.push_screen_wait(screen)` is the correct async pattern — suspends caller until modal returns a value.
- The adapter must be **async-first**: `request_approval_async` is the path called by AgentRuntime.
- Bridge between adapter and TUI: use `asyncio.Queue` or callback injection — cleanest is injecting the TUI app reference into the adapter.
- TS ref offers 4 options: Yes (once), No, Always Allow (add to policy), Deny Always — Python equivalent: Allow / Deny / Always Allow / Always Deny.
- `BypassApprovalAdapter` already exists for `--bypass-permissions` mode — don't touch it.

## Requirements

- ModalScreen shows: tool name, description, input summary
- 4 choices: **Allow once** / **Deny** / **Always allow** / **Always deny**
- Async: does not block event loop
- `TUIApprovalAdapter` implements `ApprovalAdapter` ABC
- ClaudeTUI wires `TUIApprovalAdapter` when running in TUI mode
- Fallback: `ConsoleApprovalAdapter` unchanged for non-TUI mode

## Architecture

```
TUIApprovalAdapter
  .request_approval_async()
    → await app.push_screen_wait(PermissionDialog(...))
    → returns PermissionDecision based on user choice

PermissionDialog(ModalScreen[PermissionChoice])
  compose():
    Container
      Label("Permission Required")
      Label(tool_name)
      Label(description)
      Label(input_summary)
      Button("Allow once",    id="allow")
      Button("Deny",          id="deny")
      Button("Always allow",  id="always-allow")
      Button("Always deny",   id="always-deny")
  on_button_pressed() → self.dismiss(choice)
```

**Data flow:**
```
AgentRuntime
  → approval_adapter.request_approval_async(tool, input_data, desc)
    → app.push_screen_wait(PermissionDialog(tool.name, desc, input_data))
      → user clicks button → dialog dismissed with PermissionChoice
    → adapter maps choice → PermissionDecision
  ← PermissionAllowDecision | PermissionDenyDecision
```

## Related Code Files

| File | Action | Change |
|------|--------|--------|
| `src/tui/widgets/permission_dialog.py` | Create | PermissionDialog ModalScreen |
| `src/permissions/adapter.py` | Modify | Add TUIApprovalAdapter class |
| `src/tui/tui_app.py` | Modify | Pass TUIApprovalAdapter(self) instead of NoOpApprovalAdapter |

## Implementation Steps

1. **Create** `src/tui/widgets/permission_dialog.py`:

   ```python
   from __future__ import annotations
   from enum import auto, Enum
   from typing import Any
   from textual.app import ComposeResult
   from textual.containers import Center, Vertical
   from textual.screen import ModalScreen
   from textual.widgets import Button, Label

   class PermissionChoice(Enum):
       ALLOW = auto()
       DENY = auto()
       ALWAYS_ALLOW = auto()
       ALWAYS_DENY = auto()

   class PermissionDialog(ModalScreen[PermissionChoice]):
       DEFAULT_CSS = """
       PermissionDialog {
           align: center middle;
       }
       PermissionDialog > Vertical {
           width: 60;
           height: auto;
           border: solid $warning;
           background: $surface;
           padding: 1 2;
       }
       PermissionDialog Label#title {
           text-style: bold;
           color: $warning;
       }
       PermissionDialog Button { width: 100%; margin: 0 0 1 0; }
       """

       def __init__(
           self,
           tool_name: str,
           description: str,
           input_data: dict[str, Any],
       ) -> None:
           super().__init__()
           self._tool_name = tool_name
           self._description = description
           input_str = ", ".join(f"{k}={repr(v)[:40]}" for k, v in input_data.items())
           self._input_str = input_str or "(no arguments)"

       def compose(self) -> ComposeResult:
           with Vertical():
               yield Label("⚠ Permission Required", id="title")
               yield Label(f"Tool: {self._tool_name}")
               yield Label(self._description)
               yield Label(f"Input: {self._input_str}")
               yield Button("Allow once", id="allow", variant="success")
               yield Button("Always allow", id="always-allow", variant="success")
               yield Button("Deny", id="deny", variant="error")
               yield Button("Always deny", id="always-deny", variant="error")

       def on_button_pressed(self, event: Button.Pressed) -> None:
           mapping = {
               "allow": PermissionChoice.ALLOW,
               "always-allow": PermissionChoice.ALWAYS_ALLOW,
               "deny": PermissionChoice.DENY,
               "always-deny": PermissionChoice.ALWAYS_DENY,
           }
           self.dismiss(mapping[event.button.id])
   ```

2. **Add `TUIApprovalAdapter`** to `src/permissions/adapter.py`:

   ```python
   class TUIApprovalAdapter(ApprovalAdapter):
       """Approval adapter that shows a Textual modal dialog."""

       def __init__(self, app: Any) -> None:  # Any avoids circular import
           self._app = app

       def request_approval(self, tool, input_data, description):
           # Sync fallback — not used in TUI mode
           import asyncio
           return asyncio.get_event_loop().run_until_complete(
               self.request_approval_async(tool, input_data, description)
           )

       async def request_approval_async(self, tool, input_data, description):
           from permissions.models import PermissionAllowDecision, PermissionDenyDecision
           from tui.widgets.permission_dialog import PermissionChoice, PermissionDialog

           choice = await self._app.push_screen_wait(
               PermissionDialog(tool.name, description, input_data)
           )
           if choice in (PermissionChoice.ALLOW, PermissionChoice.ALWAYS_ALLOW):
               return PermissionAllowDecision()
           return PermissionDenyDecision(message="User denied in TUI dialog")
   ```

3. **Modify** `src/tui/tui_app.py` — in `__init__`:
   - Import `TUIApprovalAdapter` from `permissions.adapter`
   - Change `approval_adapter or NoOpApprovalAdapter()` to `approval_adapter or TUIApprovalAdapter(self)`
   - Note: `self` passed in `__init__` but `push_screen_wait` only called after mount — safe.

4. **Export** `PermissionDialog` from `src/tui/widgets/__init__.py`.

## Todo List

- [ ] Create `src/tui/widgets/permission_dialog.py`
- [ ] Add `TUIApprovalAdapter` to `src/permissions/adapter.py`
- [ ] Update `tui_app.py` to use `TUIApprovalAdapter(self)` as default
- [ ] Export `PermissionDialog` from `tui/widgets/__init__.py`
- [ ] Test: trigger permission request → modal appears → Allow → tool runs
- [ ] Test: Deny → tool blocked

## Success Criteria

- Permission requests during TUI session show modal (not console print)
- All 4 choices work: Allow / Always Allow / Deny / Always Deny
- Event loop not blocked during dialog wait
- Non-TUI (CLI) mode unchanged — ConsoleApprovalAdapter still works

## Risk Assessment

| Risk | Likelihood | Mitigation |
|------|-----------|------------|
| Circular import (tui_app → adapter → permission_dialog) | Medium | Use `TYPE_CHECKING` guard + lazy imports inside method bodies |
| `push_screen_wait` called before app mounted | Low | Only called during active query (post-mount) |
| Always allow/deny not persisted to policy | Medium | Phase 2 scope: just return Allow/Deny; policy persistence is Phase 3+ |

## Security Considerations

- Always Allow / Always Deny choices are NOT persisted to policy in this phase — just one-session semantics
- Dialog shows input args truncated to 40 chars per value — prevents UI overflow from large inputs

## Next Steps

→ Phase 03 (/cost command) needs `TUIApprovalAdapter` available  
→ Policy persistence for "Always Allow" is future work (Phase 3+)
