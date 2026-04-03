# Rich vs Textual: Architecture Decision

**Date:** 2026-04-03  
**Decision:** Use BOTH - Textual as framework, Rich for rendering  
**Status:** Recommended

---

## Decision Summary

Use **Textual** for TUI application structure and **Rich** for message rendering. They are complementary, not alternatives.

---

## The Stack

```
┌─────────────────────────────────────────────┐
│     PlawCodeApp (Textual.App)             │
│  Main application, event loop, state        │
└────────────────┬────────────────────────────┘
                 │
       ┌─────────┴──────────┐
       │                    │
       ▼                    ▼
┌─────────────┐    ┌──────────────────┐
│  Widgets    │    │  MessageRenderer │
│  (Textual)  │    │     (Rich)       │
│             │    │                  │
│ - Input     │    │ - Markdown       │
│ - Dialogs   │    │ - Code blocks    │
│ - Buttons   │    │ - Panels         │
└─────────────┘    └──────────────────┘
```

---

## Concrete Example

### Phase 2 Implementation

**Main App (Textual):**
```python
# src/tui/tui_app.py
from textual.app import App
from textual.widgets import Input, RichLog
from textual.containers import Container
from rich.markdown import Markdown

class PlawCodeApp(App):
    """Main TUI application using Textual."""
    
    CSS = """
    RichLog {
        height: 1fr;
        border: solid green;
    }
    Input {
        dock: bottom;
    }
    """
    
    def compose(self):
        # Use Textual widgets for structure
        yield RichLog(id="messages", wrap=True)
        yield Input(placeholder="Ask Claude...", id="input")
    
    async def on_input_submitted(self, event):
        """Handle user input."""
        user_input = event.value
        
        # Clear input
        event.input.clear()
        
        # Display user message (using Rich)
        self.display_user_message(user_input)
        
        # Get Claude response
        async for chunk in self.runtime.run_query(user_input):
            if isinstance(chunk, Message):
                self.display_assistant_message(chunk)
    
    def display_assistant_message(self, message: Message):
        """Render Claude's response using Rich."""
        log = self.query_one("#messages", RichLog)
        
        # Use Rich to render Markdown
        md = Markdown(message.content)
        log.write(md)
    
    def display_user_message(self, text: str):
        """Display user input."""
        log = self.query_one("#messages", RichLog)
        log.write(f"[bold cyan]You:[/bold cyan] {text}")
```

**Message Renderer (Rich):**
```python
# src/tui/renderers/message_renderer.py
from rich.console import Console
from rich.markdown import Markdown
from rich.syntax import Syntax
from rich.panel import Panel

class MessageRenderer:
    """Render messages with Rich formatting."""
    
    def __init__(self, console: Console):
        self.console = console
    
    def render_markdown(self, text: str):
        """Render Markdown text."""
        md = Markdown(text)
        self.console.print(md)
    
    def render_code_block(self, code: str, language: str):
        """Render code with syntax highlighting."""
        syntax = Syntax(code, language, theme="monokai", line_numbers=True)
        self.console.print(Panel(syntax, title=f"Code: {language}"))
    
    def render_tool_result(self, tool_name: str, result: str):
        """Render tool execution result."""
        self.console.print(Panel(
            result,
            title=f"🔧 {tool_name}",
            border_style="green",
        ))
```

**Permission Dialog (Textual):**
```python
# src/permissions/interactive_adapter.py
from textual.screen import ModalScreen
from textual.widgets import Button, Static, Label
from textual.containers import Vertical, Horizontal

class PermissionDialog(ModalScreen):
    """Interactive permission dialog using Textual."""
    
    CSS = """
    PermissionDialog {
        align: center middle;
    }
    
    #dialog {
        width: 60;
        height: auto;
        border: thick $accent;
        background: $surface;
        padding: 1 2;
    }
    
    #buttons {
        width: 100%;
        height: auto;
        align: center middle;
    }
    
    Button {
        margin: 0 1;
    }
    """
    
    def __init__(self, tool_name: str, args: dict):
        super().__init__()
        self.tool_name = tool_name
        self.args = args
    
    def compose(self):
        with Vertical(id="dialog"):
            yield Static("[bold]Permission Request[/bold]")
            yield Label(f"Tool: {self.tool_name}")
            yield Static(self._format_args())
            with Horizontal(id="buttons"):
                yield Button("Approve (y)", variant="success", id="approve")
                yield Button("Deny (n)", variant="error", id="deny")
    
    def on_button_pressed(self, event):
        if event.button.id == "approve":
            self.dismiss("approve")
        elif event.button.id == "deny":
            self.dismiss("deny")
    
    def _format_args(self):
        """Format tool arguments (could use Rich here too!)"""
        from rich.table import Table
        
        table = Table()
        table.add_column("Argument")
        table.add_column("Value")
        
        for key, value in self.args.items():
            table.add_row(key, str(value)[:50])
        
        return table
```

---

## When to Use Each

### Use Textual For:

1. **Application Structure**
   - Main app class
   - Screen management
   - Layout and widgets

2. **User Interaction**
   - Input handling
   - Keyboard shortcuts
   - Mouse events

3. **Interactive Components**
   - Dialogs (permissions, confirmations)
   - Forms
   - Menus
   - Buttons

4. **State Management**
   - Reactive attributes
   - Data binding
   - Component lifecycle

**Example:**
```python
# Interactive confirmation dialog
class ConfirmDialog(ModalScreen):
    def compose(self):
        yield Label("Are you sure?")
        yield Button("Yes"), Button("No")
```

### Use Rich For:

1. **Static Output Formatting**
   - Markdown rendering
   - Syntax highlighting
   - Tables, panels, borders

2. **Console Output**
   - Colored text
   - Progress bars
   - Status messages

3. **Content Within Textual Widgets**
   - RichLog content
   - Static widget content
   - Label formatting

**Example:**
```python
# Render formatted output
console.print(Markdown("# Title\n\nContent"))
console.print(Syntax(code, "python"))
```

---

## Integration Pattern

**Best Practice:** Use Textual's `RichLog` widget to combine both:

```python
from textual.widgets import RichLog
from rich.markdown import Markdown
from rich.syntax import Syntax

class PlawCodeApp(App):
    def compose(self):
        # Textual widget that displays Rich renderables
        yield RichLog(id="messages")
    
    def display_message(self, text: str):
        log = self.query_one("#messages", RichLog)
        
        # Rich rendering inside Textual widget
        md = Markdown(text)
        log.write(md)
    
    def display_code(self, code: str, lang: str):
        log = self.query_one("#messages", RichLog)
        
        # Rich syntax highlighting
        syntax = Syntax(code, lang, theme="monokai")
        log.write(syntax)
```

This is the **sweet spot** - Textual provides the interactive structure, Rich provides beautiful rendering.

---

## Dependencies

```toml
[tool.poetry.dependencies]
# Both are needed!
textual = "^0.52.0"      # TUI framework (includes Rich)
rich = "^13.7.0"         # Explicitly for direct usage

# Note: Textual includes Rich, but we list it explicitly
# so we can use Rich directly for message rendering
```

---

## Comparison to TypeScript

| TypeScript | Python Equivalent |
|------------|-------------------|
| Ink (React for terminals) | **Textual** |
| Custom rendering | **Rich** |
| React components | Textual widgets |
| JSX | Textual compose() |
| useState | Textual reactive |

**Key insight:** Textual is Python's answer to Ink, not a competitor to Rich.

---

## Migration Strategy

### Phase 2: Start with Rich

Week 3-4: Build message renderer using Rich first:
```python
# Simple Rich-based renderer (no TUI yet)
from rich.console import Console

console = Console()
console.print(Markdown(message))
console.print(Syntax(code, "python"))
```

### Phase 2: Then wrap in Textual

Week 3-4: Integrate into Textual app:
```python
# Textual app that uses Rich rendering
class App(App):
    def compose(self):
        yield RichLog()  # Displays Rich renderables
    
    def display(self, content):
        log = self.query_one(RichLog)
        log.write(Markdown(content))  # Rich rendering
```

This incremental approach:
1. Validates Rich rendering first
2. Then adds Textual interactivity
3. Reduces risk of doing both at once

---

## Common Pitfalls to Avoid

### ❌ Don't: Try to do everything in Rich
```python
# Rich can't do interactive dialogs!
from rich.prompt import Confirm

# This blocks the entire app - bad for async TUI
result = Confirm.ask("Approve?")  # Blocking!
```

### ✅ Do: Use Textual for interactivity
```python
# Textual handles async dialogs properly
class Dialog(ModalScreen):
    def compose(self):
        yield Button("Approve")

result = await self.push_screen_wait(Dialog())
```

### ❌ Don't: Reinvent Rich's rendering in Textual
```python
# Don't manually format Markdown in Textual
def format_markdown(text):
    # ... 100 lines of regex parsing ...
```

### ✅ Do: Use Rich for rendering
```python
# Let Rich handle it
from rich.markdown import Markdown

log.write(Markdown(text))
```

---

## Performance Considerations

- **Rich**: Fast, optimized for streaming output
- **Textual**: Reactive updates, efficient DOM-like rendering
- **Together**: Rich renders to "rich text", Textual displays it

**Benchmark (Phase 2 target):**
- Render 100-message conversation: <500ms
- Syntax highlight 1000 lines of code: <100ms
- Show permission dialog: <50ms
- Overall TUI responsiveness: <16ms (60fps)

---

## Resources

**Textual:**
- Docs: https://textual.textualize.io/
- Examples: Check out their widget gallery
- Similar to: React, Ink

**Rich:**
- Docs: https://rich.readthedocs.io/
- Examples: Markdown, Syntax, Panel, Table
- Similar to: Chalk, cli-color (but much richer)

---

## Decision Rationale

| Criterion | Rich | Textual | Winner |
|-----------|------|---------|--------|
| Message rendering | ✅ Perfect | 🟡 Can do | **Rich** |
| Interactive dialogs | ❌ Can't do | ✅ Perfect | **Textual** |
| Markdown | ✅ Built-in | 🟡 Via Rich | **Rich** |
| Syntax highlighting | ✅ Built-in | 🟡 Via Rich | **Rich** |
| User input | ❌ Blocking | ✅ Async | **Textual** |
| App structure | ❌ Not for apps | ✅ Purpose-built | **Textual** |
| Keyboard shortcuts | ❌ No | ✅ Yes | **Textual** |
| Learning curve | Low | Medium | **Rich** |

**Conclusion:** Use both - they excel at different things and work perfectly together.

---

## Example: Complete Flow

```python
# 1. Textual app structure
class PlawCodeApp(App):
    def compose(self):
        yield RichLog(id="output")
        yield Input(id="input")
    
    # 2. User types message (Textual handles input)
    async def on_input_submitted(self, event):
        user_msg = event.value
        
        # 3. Show user message (Rich renders it)
        self.render_message(user_msg, role="user")
        
        # 4. Check permissions (Textual dialog)
        if await self.needs_approval():
            approved = await self.show_permission_dialog()
            if not approved:
                return
        
        # 5. Execute tool and show result (Rich renders it)
        result = await self.execute_tool()
        self.render_tool_result(result)
    
    def render_message(self, text, role):
        """Rich rendering inside Textual widget"""
        log = self.query_one("#output", RichLog)
        
        if role == "user":
            log.write(f"[cyan]You:[/cyan] {text}")
        else:
            # Rich Markdown rendering
            log.write(Markdown(text))
    
    async def show_permission_dialog(self):
        """Textual interactive dialog"""
        dialog = PermissionDialog()
        result = await self.push_screen_wait(dialog)
        return result == "approve"
    
    def render_tool_result(self, result):
        """Rich formatted output"""
        log = self.query_one("#output", RichLog)
        
        # Rich Panel with syntax highlighting
        syntax = Syntax(result, "python")
        panel = Panel(syntax, title="Tool Result")
        log.write(panel)
```

---

**Final Recommendation:** Use Textual for structure, Rich for beauty. They're designed to work together!
