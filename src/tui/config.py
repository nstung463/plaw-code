"""Configuration for TUI."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ThemeColors:
    """Theme color palette."""

    bg: str
    surface: str
    surface_light: str
    border: str
    text: str
    text_muted: str
    primary: str
    secondary: str
    accent: str
    success: str
    warning: str
    error: str
    user_message: str
    assistant_message: str
    tool_message: str
    system_message: str


DARK_THEME = ThemeColors(
    bg="rgb(30,30,30)",
    surface="rgb(40,40,40)",
    surface_light="rgb(55,55,55)",
    border="rgb(136,136,136)",
    text="rgb(255,255,255)",
    text_muted="rgb(153,153,153)",
    primary="rgb(215,119,87)",
    secondary="rgb(177,185,249)",
    accent="rgb(137,201,191)",
    success="rgb(78,186,101)",
    warning="rgb(255,193,7)",
    error="rgb(255,107,128)",
    user_message="rgb(78,186,101)",
    assistant_message="rgb(215,119,87)",
    tool_message="rgb(177,185,249)",
    system_message="rgb(255,193,7)",
)

LIGHT_THEME = ThemeColors(
    bg="rgb(250,250,250)",
    surface="rgb(240,240,240)",
    surface_light="rgb(255,255,255)",
    border="rgb(180,180,180)",
    text="rgb(30,30,30)",
    text_muted="rgb(100,100,100)",
    primary="rgb(195,77,35)",
    secondary="rgb(66,100,180)",
    accent="rgb(37,139,130)",
    success="rgb(46,125,50)",
    warning="rgb(245,127,23)",
    error="rgb(200,50,50)",
    user_message="rgb(46,125,50)",
    assistant_message="rgb(195,77,35)",
    tool_message="rgb(66,100,180)",
    system_message="rgb(245,127,23)",
)

THEMES = {
    "dark": DARK_THEME,
    "light": LIGHT_THEME,
}

DEFAULT_THEME = "dark"

MAX_SESSIONS = 20
MAX_HISTORY = 100
MAX_TOOL_OUTPUT = 500
MAX_MESSAGE_PREVIEW = 60
WELCOME_MESSAGE = "plaw-code CLI"
PROMPT = ">>>"
APP_TITLE = "plaw-code"
