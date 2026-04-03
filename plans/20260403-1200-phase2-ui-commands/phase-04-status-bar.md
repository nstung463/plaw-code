# Phase 04 — Status Bar Token Budget Wiring

## Context Links
- [Parent plan](plan.md)
- [Phase 03](phase-03-commands.md) — exposes token_budget_tracker
- Source: `src/tui/widgets/status_bar.py`
- Source: `src/tui/tui_app.py`
- Source: `src/core/token_budget.py` — TokenBudget dataclass
- TS ref: `plaw-code-source/components/Spinner.tsx` (token display: "X / Y tokens (Z%)")

## Overview

| Field | Value |
|-------|-------|
| Date | 2026-04-03 |
| Priority | Medium |
| Status | ⬜ Pending |
| Depends on | Phase 03 |

`StatusBar` has model/cwd/session/processing slots but no token info.  
`TokenBudgetTracker` in AgentRuntime tracks usage after each turn.  
Goal: after each query turn, update status bar with `{used} / {limit} tokens ({pct}%)`.

## Key Insights

- `TokenBudget` dataclass has: `total_tokens`, `context_window`, `usage_ratio` — everything needed.
- `TokenBudget.__str__()` already returns `"Token Budget: 12,345 / 200,000 (6.2%)"` — reuse it.
- Update timing: after each assistant response (in `tui_app._process_input()` callback chain).
- `StatusBar` already has `_update_display()` pattern — add a `set_token_budget(budget)` method.
- TS ref shows warning color when approaching limit — replicate: yellow at >70%, red at >90%.

## Requirements

- Status bar shows token info after first response: `12,345 / 200,000 (6.2%)`
- Color changes: normal → yellow at >70% → red at >90%
- Updates each turn (not just on first)
- If no budget yet: no token slot shown (blank)
- Truncate model name to make room (already truncated to 20 chars)

## Architecture

```
StatusBar
  _token_budget: TokenBudget | None = None
  set_token_budget(budget: TokenBudget) → _update_display()
  _update_display():
    if _token_budget:
      pct = usage_ratio * 100
      color = "red" if pct > 90 else ("yellow" if pct > 70 else "green")
      token_widget.update(f"[{color}]{total:,}/{context:,} ({pct:.0f}%)[/]")
```

**Layout change:**  
Add `Static("", id="status-tokens")` to `compose()`.

**CSS adjustment:**  
Use `StatusBar > Static` layout — add `#status-tokens` with `width: 1fr` or fixed width.

**Token update flow:**
```
tui_app._process_input()
  → QueryExecutor runs query
  → on completion: get budget from engine.budget_tracker
  → status_bar.set_token_budget(budget)
```

## Related Code Files

| File | Action | Change |
|------|--------|--------|
| `src/tui/widgets/status_bar.py` | Modify | Add token slot + set_token_budget() |
| `src/tui/tui_app.py` | Modify | Call set_token_budget after query completion |
| `src/tui/tui_query.py` | Possibly modify | Return or expose budget after query |

## Implementation Steps

1. **Modify** `src/tui/widgets/status_bar.py`:
   - Add `from core.token_budget import TokenBudget` import
   - Add `_token_budget: TokenBudget | None = None` to `__init__`
   - Add `Static("", id="status-tokens")` to `compose()` after existing statics
   - Add `set_token_budget(budget: TokenBudget) → None` method
   - Update `_update_display()` to render token info with color logic:

   ```python
   def set_token_budget(self, budget: TokenBudget) -> None:
       self._token_budget = budget
       self._update_display()

   # In _update_display():
   tokens_widget = self.query_one("#status-tokens", Static)
   if self._token_budget:
       pct = self._token_budget.usage_ratio * 100
       color = "red" if pct > 90 else ("yellow" if pct > 70 else "green")
       used = self._token_budget.total_tokens
       limit = self._token_budget.context_window
       tokens_widget.update(f"[{color}]{used:,}/{limit:,} ({pct:.0f}%)[/]")
   else:
       tokens_widget.update("")
   ```

2. **Modify** `src/tui/tui_app.py` — after `_process_input()` returns:
   ```python
   # After status_bar.set_processing(False)
   budget = self._app.engine.get_current_budget()  # add this method or use tracker
   if budget:
       status_bar.set_token_budget(budget)
   ```

3. **Add** `get_current_budget()` to `PlawCodeApp` or expose via QueryExecutor's result.

## Todo List

- [ ] Add token budget import + field to StatusBar
- [ ] Add `Static("", id="status-tokens")` to StatusBar.compose()
- [ ] Implement `set_token_budget()` method
- [ ] Add color logic in `_update_display()`
- [ ] Expose `get_current_budget()` on PlawCodeApp or engine
- [ ] Call `set_token_budget()` in `tui_app.py` after each query
- [ ] Verify CSS layout doesn't overflow at narrow terminal widths

## Success Criteria

- After first assistant response: status bar shows token count
- Green → Yellow (>70%) → Red (>90%) color transitions work
- Updates after each subsequent response
- No layout overflow at 80-col terminal

## Risk Assessment

| Risk | Likelihood | Mitigation |
|------|-----------|------------|
| AgentRuntime doesn't expose budget externally | Medium | Add `get_current_budget()` method to PlawCodeApp |
| Status bar too wide with token info | Medium | Reduce model truncation to 15 chars; token info fixed ~25 chars |
| Budget not updated if query uses streaming | Low | Track budget in QueryExecutor callback chain |

## Security Considerations

- Token count is local runtime data — no sensitivity

## Next Steps

→ Phase 05: Write tests for all 4 phases
