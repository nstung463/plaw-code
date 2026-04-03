# Phase 05 — Tests

## Context Links
- [Parent plan](plan.md)
- All prior phases

## Overview

| Field | Value |
|-------|-------|
| Date | 2026-04-03 |
| Priority | High |
| Status | ⬜ Pending |
| Depends on | Phases 01–04 complete |

## Test Strategy

- Use `pytest` + `pytest-asyncio` (already in project)
- Textual UI tests: use `textual.testing.Pilot` for widget interaction
- Command handler tests: unit tests on `CommandHandler` methods with mocked `PlawCodeApp`
- No mocks for file I/O tests — use `tmp_path` fixture

## Test Files & Coverage

### `tests/test_phase2_markdown.py`
Tests for AssistantMessage markdown rendering:
```python
async def test_assistant_message_renders_markdown():
    app = ClaudeTUI(...)
    async with app.run_test() as pilot:
        # Mount AssistantMessage with markdown content
        # Assert Markdown widget is child
        # Assert code block present in widget tree

def test_assistant_message_plain_text():
    # Plain text (no markdown) renders without error

def test_other_message_types_still_static():
    # UserMessage, ErrorMessage etc. still extend Static
```

### `tests/test_phase2_permission_dialog.py`
```python
async def test_permission_dialog_allow():
    # Push PermissionDialog, click Allow, assert PermissionChoice.ALLOW returned

async def test_permission_dialog_deny():
    # Push PermissionDialog, click Deny, assert PermissionChoice.DENY returned

async def test_permission_dialog_always_allow():
    # Click Always allow → PermissionChoice.ALWAYS_ALLOW

async def test_tui_approval_adapter_allow(mock_app):
    # TUIApprovalAdapter.request_approval_async → mock push_screen_wait → ALLOW
    # → returns PermissionAllowDecision

async def test_tui_approval_adapter_deny(mock_app):
    # → returns PermissionDenyDecision
```

### `tests/test_phase2_commands.py`
```python
def test_mcp_list_no_servers(mock_app):
    handler = CommandHandler(mock_app, Path("."), Path("."))
    output = []
    handler.handle_mcp("/mcp", output.append, output.append)
    assert "No MCP servers" in output[0] or len(output) > 0

def test_cost_no_budget(mock_app):
    handler.handle_cost(output.append)
    assert "No token data" in output[0]

def test_cost_with_budget(mock_app_with_budget):
    # Mock budget: 10000 input, 2000 output, 200000 context
    handler.handle_cost(output.append)
    assert "12,000" in output[0]  # total tokens
    assert "$" in output[0]  # cost estimate

def test_export_no_session(mock_app):
    handler.handle_export(output.append, errors.append)
    assert "No active session" in errors[0]

def test_export_with_session(mock_app, tmp_path):
    # mock history.load returns 2 messages
    handler._session_id = "test-id"
    handler.handle_export(output.append, errors.append, cwd=tmp_path)
    assert any(tmp_path.glob("claude-export-*.txt"))
    exported = list(tmp_path.glob("claude-export-*.txt"))[0].read_text()
    assert "[User]" in exported

def test_clear_resets_state(mock_app):
    cleared = []
    handler.handle_clear(lambda: cleared.append(True), output.append)
    assert cleared  # callback called
```

### `tests/test_phase2_status_bar.py`
```python
def test_status_bar_no_budget():
    bar = StatusBar()
    bar._update_display()  # no error, token slot empty

def test_status_bar_set_token_budget_normal():
    budget = TokenBudget(200000, 5000, 2000, 7000)
    bar = StatusBar()
    bar.set_token_budget(budget)
    # usage_ratio = 3.5% → color green

def test_status_bar_warn_threshold():
    budget = TokenBudget(200000, 100000, 45000, 145000)  # 72.5%
    bar.set_token_budget(budget)
    # color yellow

def test_status_bar_critical_threshold():
    budget = TokenBudget(200000, 170000, 15000, 185000)  # 92.5%
    bar.set_token_budget(budget)
    # color red
```

## Todo List

- [ ] Create `tests/test_phase2_markdown.py`
- [ ] Create `tests/test_phase2_permission_dialog.py`
- [ ] Create `tests/test_phase2_commands.py`
- [ ] Create `tests/test_phase2_status_bar.py`
- [ ] Run `pytest tests/test_phase2_*.py -v`
- [ ] Run full suite `pytest` — confirm no regressions

## Success Criteria

- All Phase 2 tests pass
- No existing tests broken
- Coverage: >80% on new code paths

## Risk Assessment

| Risk | Likelihood | Mitigation |
|------|-----------|------------|
| Textual Pilot async tests need special setup | Medium | Use `@pytest.mark.asyncio` + `app.run_test()` |
| CommandHandler needs session_id access | Medium | Store `_session_id` on handler (passed from tui_app) |
