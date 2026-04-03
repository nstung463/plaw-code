# Phase 01 — Rich Markdown Rendering

## Context Links
- [Parent plan](plan.md)
- Source: `src/tui/widgets/messages.py`
- TS ref: `plaw-code-source/utils/markdown.ts`

## Overview

| Field | Value |
|-------|-------|
| Date | 2026-04-03 |
| Priority | High |
| Status | ⬜ Pending |
| Depends on | None |

AssistantMessage currently extends `Static` and renders plain text.  
Goal: render markdown (bold, italic, code blocks with syntax highlight, bullet lists, blockquotes).

## Key Insights

- Textual ships `textual.widgets.Markdown` — a native widget that renders CommonMark markdown with Rich under the hood. No extra dependency.
- `Static` accepts Rich markup but NOT markdown — must swap widget type for `AssistantMessage` only.
- `Markdown` widget auto-sizes to content (height: auto), matching current `MessageBase` behavior.
- TS ref uses `marked` + `cli-highlight` — Python equivalent is Textual's built-in `Markdown` which uses Pygments for code blocks.
- Other message types (UserMessage, ToolCallMessage etc.) stay as `Static` — plain text is appropriate.

## Requirements

- AssistantMessage renders CommonMark: **bold**, *italic*, `inline code`, fenced code blocks (syntax highlighted), bullet/ordered lists, blockquotes
- Preserve left border (border-left CSS) from existing theme
- Height auto (no scrollbar inside message)
- No new Python package required (textual already installed)
- Fallback: if content is plain text (no markdown), render cleanly

## Architecture

```
AssistantMessage(Widget)          # was Static, now custom Widget
  └── Markdown(content)           # textual.widgets.Markdown child
```

**CSS Strategy:**  
`AssistantMessage` keeps `border-left` + padding from `MessageBase`.  
Inner `Markdown` widget gets `background: transparent`.

**Content flow:**  
```python
# Before
AssistantMessage("Hello **world**")  → Static renders plain text

# After  
AssistantMessage("Hello **world**")  → Markdown renders bold "world"
```

## Related Code Files

| File | Action | Change |
|------|--------|--------|
| `src/tui/widgets/messages.py` | Modify | Swap AssistantMessage from Static → Widget with Markdown child |
| `src/tui/tui_app.py` | No change | Already calls `AssistantMessage(msg)` correctly |

## Implementation Steps

1. **Open** `src/tui/widgets/messages.py`

2. **Add import** at top:
   ```python
   from textual.app import ComposeResult
   from textual.widget import Widget
   from textual.widgets import Markdown, Static
   ```

3. **Rewrite `AssistantMessage`** (keep `MessageBase` for all others):
   ```python
   class AssistantMessage(Widget):
       """Assistant message with markdown rendering."""

       DEFAULT_CSS = f"""
       AssistantMessage {{
           height: auto;
           margin: 0 0 1 0;
           padding: 0 1 0 2;
           background: transparent;
           border-left: solid {DARK_THEME.assistant_message};
       }}
       AssistantMessage Markdown {{
           background: transparent;
           padding: 0;
           margin: 0;
       }}
       """

       def __init__(self, content: str, **kwargs) -> None:
           super().__init__(**kwargs)
           self._content = content

       def compose(self) -> ComposeResult:
           yield Markdown(self._content)
   ```

4. **Verify** `MessageBase` still inherited by UserMessage, SystemMessage, ErrorMessage, AppMessage, ToolCallMessage, ToolResultMessage — no changes needed.

5. **Check** `tui_app.py` line 175: `lambda msg: self._mount_message(AssistantMessage(msg))` — still valid, no change.

## Todo List

- [ ] Add Widget/Markdown imports to messages.py
- [ ] Rewrite AssistantMessage class
- [ ] Verify CSS border-left + transparent background renders correctly
- [ ] Manual smoke test: send a message with code block → confirm syntax highlight
- [ ] Confirm no height/scroll regression

## Success Criteria

- `AssistantMessage("# Hello\n**bold** and `code`")` renders heading, bold, inline code
- Fenced code blocks show syntax highlight
- Border-left color matches theme
- `Static` behavior preserved for all other message types

## Risk Assessment

| Risk | Likelihood | Mitigation |
|------|-----------|------------|
| Markdown widget height not auto | Medium | Set `height: auto` on both outer widget and Markdown |
| Textual version doesn't support Markdown widget | Low | Check pyproject.toml version; Markdown added in textual 0.11 |
| Performance on very long responses | Low | Textual lazy-renders; acceptable for chat UI |

## Security Considerations

- Markdown rendered client-side only, no HTML injection risk (Textual's Markdown is not HTML)
- Content comes from LLM responses — no user-controlled HTML

## Next Steps

→ Phase 02 (Permission Dialog) can start in parallel after this.
