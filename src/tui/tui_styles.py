"""CSS styles for the Textual TUI."""

from tui.config import DARK_THEME

TUI_CSS = f"""
/* ── Screen / base layout ─────────────────────────────────────────── */
Screen {{
    layout: vertical;
    layers: base autocomplete;
    background: {DARK_THEME.bg};
    color: {DARK_THEME.text};
    overflow: hidden;
}}

* {{
    scrollbar-size-vertical: 1;
}}

#main-container {{
    height: 1fr;
    min-height: 0;
    overflow: hidden;
}}

/* ── Chat / messages ──────────────────────────────────────────────── */
#chat {{
    height: 1fr;
    min-height: 0;
    padding: 1 2;
    background: {DARK_THEME.bg};
}}

#messages {{
    layout: vertical;
    height: auto;
    width: 100%;
}}

#welcome-banner {{
    height: auto;
    margin-bottom: 1;
    border-bottom: dashed {DARK_THEME.border};
}}

/* ── Input area ──────────────────────────────────────────────────── */
#input-area {{
    height: auto;
    min-height: 5;
    max-height: 25;
    background: {DARK_THEME.surface};
    padding: 0 1;
    border-top: heavy {DARK_THEME.primary};
}}

ChatInput {{
    height: auto;
    min-height: 3;
    padding: 0 1;
    background: {DARK_THEME.surface};
}}

#prompt {{
    color: {DARK_THEME.primary};
    width: auto;
    padding: 0 1 0 0;
    content-align: center middle;
}}

#input {{
    width: 1fr;
    height: 3;
    min-height: 3;
    background: {DARK_THEME.surface_light};
    color: {DARK_THEME.text};
    border: tall {DARK_THEME.border};
}}

#input:focus {{
    border: tall {DARK_THEME.primary};
}}

/* ── Status bar ───────────────────────────────────────────────────── */
#status-bar {{
    height: 1;
    background: {DARK_THEME.surface};
    color: {DARK_THEME.text_muted};
    border-top: solid {DARK_THEME.border};
}}

/* ── Tool call / result widgets ───────────────────────────────────── */
ToolCallMessage {{
    margin: 0 0 0 0;
}}

ToolResultMessage {{
    margin: 0 0 1 0;
}}

/* ── Thinking widget ──────────────────────────────────────────────── */
ThinkingMessage {{
    margin: 0 0 1 0;
}}

/* ── Compact boundary ─────────────────────────────────────────────── */
CompactBoundaryMessage {{
    margin: 1 0;
}}

/* ── Completion popup ─────────────────────────────────────────────── */
#completion-popup {{
    height: auto;
    max-height: 12;
    width: 100%;
    margin-left: 3;
    margin-top: 0;
    padding: 0;
    background: {DARK_THEME.bg};
    color: {DARK_THEME.text};
}}

/* ── Footer ───────────────────────────────────────────────────────── */
Footer {{
    background: {DARK_THEME.surface};
    color: {DARK_THEME.text_muted};
}}
"""

# Backward-compatible alias.
SIMPLE_TUI_CSS = TUI_CSS
