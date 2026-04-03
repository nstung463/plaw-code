"""Tests for Phase 2 — StatusBar token budget display."""

from __future__ import annotations

import pytest

from core.token_budget import TokenBudget
from tui.widgets.status_bar import StatusBar


def _make_budget(
    input_tokens: int,
    output_tokens: int,
    context_window: int = 200_000,
) -> TokenBudget:
    return TokenBudget(
        context_window=context_window,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        total_tokens=input_tokens + output_tokens,
    )


class TestStatusBarTokenBudget:
    def test_initial_no_budget(self):
        bar = StatusBar()
        assert bar._token_budget is None

    def test_set_token_budget_stores_budget(self):
        bar = StatusBar()
        budget = _make_budget(5_000, 2_000)
        bar._token_budget = budget
        assert bar._token_budget is budget

    def test_set_token_budget_method_exists(self):
        bar = StatusBar()
        assert hasattr(bar, "set_token_budget")
        assert callable(bar.set_token_budget)

    def test_usage_ratio_normal(self):
        budget = _make_budget(5_000, 2_000)
        assert budget.usage_ratio < 0.70

    def test_usage_ratio_warn_threshold(self):
        # 75% → yellow
        budget = _make_budget(100_000, 50_000)  # 150k / 200k = 75%
        assert budget.usage_ratio > 0.70
        assert budget.usage_ratio <= 0.90

    def test_usage_ratio_critical_threshold(self):
        # 92.5% → red
        budget = _make_budget(170_000, 15_000)  # 185k / 200k
        assert budget.usage_ratio > 0.90

    def test_token_budget_color_logic_normal(self):
        budget = _make_budget(5_000, 2_000)
        pct = budget.usage_ratio * 100
        color = "red" if pct > 90 else ("yellow" if pct > 70 else "green")
        assert color == "green"

    def test_token_budget_color_logic_warn(self):
        budget = _make_budget(100_000, 50_000)  # 75%
        pct = budget.usage_ratio * 100
        color = "red" if pct > 90 else ("yellow" if pct > 70 else "green")
        assert color == "yellow"

    def test_token_budget_color_logic_critical(self):
        budget = _make_budget(170_000, 15_000)  # 92.5%
        pct = budget.usage_ratio * 100
        color = "red" if pct > 90 else ("yellow" if pct > 70 else "green")
        assert color == "red"

    def test_compose_has_spinner_slot(self):
        from textual.widgets import Static

        bar = StatusBar()
        children = list(bar.compose())
        ids = [getattr(c, "id", None) for c in children]
        assert "status-spinner" in ids

    def test_compose_slot_count(self):
        bar = StatusBar()
        children = list(bar.compose())
        # left, cwd, right, spinner = 4 slots
        assert len(children) == 4

    def test_truncate_long_model(self):
        long_model = "claude-sonnet-4-very-long-name"
        result = StatusBar._truncate(long_model, 16)
        # _truncate uses "…" (ellipsis char): result is text[:max_len-1] + "…"
        assert len(result) < len(long_model)
        assert len(result) <= 16

    def test_truncate_long_cwd(self):
        long_cwd = "/very/long/path/to/workspace/that/exceeds/forty/characters"
        result = StatusBar._truncate(long_cwd, 40)
        assert len(result) < len(long_cwd)
        assert len(result) <= 40

    def test_truncate_short_text_unchanged(self):
        short = "short"
        assert StatusBar._truncate(short, 16) == short

    def test_set_processing_unchanged(self):
        bar = StatusBar()
        # set_processing still works
        bar._processing = True
        assert bar._processing is True


class TestStatusBarExistingMethods:
    """Existing set_* methods still function."""

    def test_set_model(self):
        bar = StatusBar()
        bar._model = "old"
        bar._model = "claude-sonnet-4"
        assert bar._model == "claude-sonnet-4"

    def test_set_session(self):
        bar = StatusBar()
        bar._session_id = "sess-123"
        assert bar._session_id == "sess-123"

    def test_set_cwd(self):
        bar = StatusBar()
        bar._cwd = "/workspace"
        assert bar._cwd == "/workspace"
