# Phase 2: UI & Commands — Implementation Plan

**Date:** 2026-04-03  
**Priority:** High  
**Status:** Planning

## Overview

Implements 7 missing features completing the Python plaw-code TUI:
rich markdown rendering, TUI permission dialogs, 4 new slash commands (/mcp /cost /export /clear), and status bar token wiring.

## Phases

| # | Phase | Status | Priority | File |
|---|-------|--------|----------|------|
| 01 | Rich Markdown Rendering | ⬜ Pending | High | [phase-01](phase-01-rich-markdown.md) |
| 02 | TUI Permission Dialog | ⬜ Pending | High | [phase-02](phase-02-permission-dialog.md) |
| 03 | New Commands (mcp/cost/export/clear) | ⬜ Pending | High | [phase-03](phase-03-commands.md) |
| 04 | Status Bar Token Budget Wiring | ⬜ Pending | Medium | [phase-04](phase-04-status-bar.md) |
| 05 | Tests | ⬜ Pending | High | [phase-05](phase-05-tests.md) |

## Key Dependencies

- Phase 01 → no deps (self-contained widget change)
- Phase 02 → no deps (new adapter + modal)
- Phase 03 → Phase 02 (TUIApprovalAdapter needed by mcp command), TokenBudget (already exists)
- Phase 04 → Phase 03 (cost data exposes token state)
- Phase 05 → all phases done

## Files Modified / Created

**Modified:**
- `src/tui/widgets/messages.py` — add markdown rendering to AssistantMessage
- `src/tui/widgets/status_bar.py` — add token budget slot
- `src/tui/tui_commands.py` — add handlers for /mcp /cost /export /clear
- `src/tui/tui_app.py` — wire TUIApprovalAdapter, token budget updates
- `src/commands/factory.py` — register 4 new commands
- `src/permissions/adapter.py` — add TUIApprovalAdapter

**Created:**
- `src/tui/widgets/permission_dialog.py` — Textual ModalScreen
- `src/commands/mcp_command.py`
- `src/commands/cost_command.py`
- `src/commands/export_command.py`
- `src/commands/clear_command.py`
- `tests/test_phase2_*.py` — test files per phase

## Success Criteria

- AssistantMessage renders markdown (bold, code blocks, lists)
- Permission requests show TUI modal (not console print)
- /mcp lists servers + enable/disable/reconnect subcommands
- /cost shows tokens + USD estimate
- /export writes .txt file to cwd
- /clear wipes messages + resets session
- Status bar shows `{used} / {limit} tokens ({pct}%)`
- All existing tests still pass
