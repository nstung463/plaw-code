"""Theme management for TUI."""

from __future__ import annotations

from tui.config import DEFAULT_THEME, THEMES, ThemeColors


def get_theme(name: str = DEFAULT_THEME) -> ThemeColors:
    """Get theme colors by name."""
    return THEMES.get(name, THEMES[DEFAULT_THEME])


def get_css_variables(colors: ThemeColors) -> dict[str, str]:
    """Generate CSS variable definitions from theme colors."""
    return {
        "bg": colors.bg,
        "surface": colors.surface,
        "surface-light": colors.surface_light,
        "border": colors.border,
        "text": colors.text,
        "text-muted": colors.text_muted,
        "primary": colors.primary,
        "secondary": colors.secondary,
        "accent": colors.accent,
        "success": colors.success,
        "warning": colors.warning,
        "error": colors.error,
        "user-message": colors.user_message,
        "assistant-message": colors.assistant_message,
        "tool-message": colors.tool_message,
        "system-message": colors.system_message,
    }
