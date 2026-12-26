"""Central Python-side palette for the launcher.

Mirrors the CSS tokens in ui/styles/tokens.css. When adding a new theme:
  - add a `[data-theme="id"]` block in ui/styles/tokens.css
  - add the id to THEMES in ui/runtime/theme.js
  - add its palette here in THEMES and switch with set_theme(id)
Default theme is "dark"; no config key is required to start.
"""
from __future__ import annotations

import threading

THEMES: dict[str, dict[str, str]] = {
    "dark": {
        # Account / runtime status colors (sent to the UI via STATE_META and
        # runtime_view_model status labels).
        "state_idle": "#6b7280",
        "state_ready": "#3b82f6",
        "state_queued": "#8b5cf6",
        "state_launching": "#f59e0b",
        "state_verify": "#f59e0b",
        "state_in_game": "#10b981",
        "state_crash": "#ef4444",
        "state_failed": "#ef4444",
        "state_network_lost": "#f97316",
        "state_cooldown": "#6b7280",
        "hold_retry": "#f97316",
        "hold_error": "#ef4444",
        "hold_warn": "#fcd34d",
        "hold_patch": "#f0c76f",
        "recovery_idle": "#a1a1aa",
        "waiting_lua": "#38bdf8",
        # Qt window shell (desktop/webview_window.py), matches --bg / --border-strong
        "shell_bg": "#151515",
        "shell_border": "#333333",
    },
    "light": {
        # Status colors use darker shades for contrast on light surfaces.
        "state_idle": "#6b7280",
        "state_ready": "#2563eb",
        "state_queued": "#7c3aed",
        "state_launching": "#b45309",
        "state_verify": "#b45309",
        "state_in_game": "#15803d",
        "state_crash": "#dc2626",
        "state_failed": "#dc2626",
        "state_network_lost": "#c2410c",
        "state_cooldown": "#6b7280",
        "hold_retry": "#c2410c",
        "hold_error": "#dc2626",
        "hold_warn": "#a16207",
        "hold_patch": "#a16207",
        "recovery_idle": "#71717a",
        "waiting_lua": "#0369a1",
        # Qt window shell (desktop/webview_window.py), matches --bg / --border-strong
        "shell_bg": "#f4f4f4",
        "shell_border": "#d6d6d6",
    },
    "thunder-night": {
        # Status colors follow the dark palette; --info is the cyan accent here.
        "state_idle": "#6b7280",
        "state_ready": "#3b82f6",
        "state_queued": "#8b5cf6",
        "state_launching": "#f59e0b",
        "state_verify": "#f59e0b",
        "state_in_game": "#10b981",
        "state_crash": "#ef4444",
        "state_failed": "#ef4444",
        "state_network_lost": "#f97316",
        "state_cooldown": "#6b7280",
        "hold_retry": "#f97316",
        "hold_error": "#ef4444",
        "hold_warn": "#fcd34d",
        "hold_patch": "#f0c76f",
        "recovery_idle": "#a1a1aa",
        "waiting_lua": "#60c5e8",
        # Qt window shell (desktop/webview_window.py), matches --bg / --border-strong
        "shell_bg": "#131619",
        "shell_border": "#2c323b",
    },
}

DEFAULT_THEME = "dark"
_LOCK = threading.RLock()
_current: str = DEFAULT_THEME


def theme_ids() -> tuple[str, ...]:
    return tuple(THEMES)


def current_theme() -> str:
    with _LOCK:
        return _current


def set_theme(theme_id: str) -> str:
    global _current
    with _LOCK:
        if theme_id not in THEMES:
            raise ValueError(f"unknown theme: {theme_id!r}")
        _current = theme_id
        return _current


def palette(theme_id: str | None = None) -> dict[str, str]:
    """Return a copy of the active (or requested) theme's color tokens."""
    with _LOCK:
        key = theme_id if theme_id is not None else _current
    if key not in THEMES:
        key = DEFAULT_THEME
    return dict(THEMES[key])


def color(token: str, theme_id: str | None = None) -> str:
    """Look up one theme color by token name, falling back to the default theme."""
    colors = palette(theme_id)
    return colors.get(token, THEMES[DEFAULT_THEME].get(token, ""))


# ANSI console colors (infra/console_activity.py). Kept here alongside the
# themed palette so console output can be re-colored from one place too.
CONSOLE_COLORS: dict[str, str] = {
    "dim": "\x1b[90m",
    "white": "\x1b[97m",
    "gold": "\x1b[38;2;255;215;0m",
    "public_server": "\x1b[38;2;121;85;72m",
    "reload_stamp": "\x1b[38;2;135;206;235m",
    "gray": "\x1b[38;2;128;128;128m",
    "disconnected": "\x1b[38;2;255;0;0m",
    "disconnect_stamp": "\x1b[38;2;255;127;80m",
    "ok": "\x1b[92m",
    "warn": "\x1b[93m",
    "fail": "\x1b[91m",
    "info": "\x1b[96m",
}
