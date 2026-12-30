"""Window-text detectors for captcha, identity-lock and recovery screens.

One cheap source, no screenshots, no network:

Window text (local, fast): EnumWindows + GetWindowTextW for the bound PID,
matched with the keyword guards in ``services.guards.captcha_guard`` and
``services.guards.verify_guard``.

Cookie verdicts are classified at validation/import time by
``services.roblox.roblox_validation``. Disconnect detection is owned by the
Lua GuiService error-code events (``runtime/lua/lua_rejoin_events.py``) and
the liveness watchdog.

Roblox shows an auto-passing "Security Verification" page that looks like a
captcha for a moment, so one sighting must never kill the game. A hold needs
the same challenge on the same bound PID for CONFIRM_SECONDS; the single
``_challenge_suspicion`` slot on the account owns that state for both
detectors.
"""
from __future__ import annotations

from typing import Any

from runtime.maintenance.window_text import collect_window_text, make_text_collector
from services.guards.captcha_guard import CAPTCHA_REASON, is_captcha_window_texts
from services.guards.verify_guard import (
    LOCKED_REASON,
    RECOVERY_REASON,
    is_locked_window_texts,
    is_recovery_window_texts,
)

CONFIRM_SECONDS = 15.0


def read_window_texts(pid: int | None) -> list[str]:
    """Read visible window + child control texts for a PID (text only)."""
    if not pid:
        return []
    try:
        import ctypes

        user32 = ctypes.windll.user32  # Windows only; AttributeError elsewhere
    except Exception:
        return []
    try:
        texts: list[str] = []
        seen = set()
        WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_long)
        child_callback = make_text_collector(user32, seen, texts)

        def _enum_callback(hwnd, lparam):
            win_pid = ctypes.c_ulong(0)
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(win_pid))
            if int(win_pid.value or 0) != int(pid):
                return True
            collect_window_text(user32, hwnd, seen, texts)
            user32.EnumChildWindows(
                ctypes.c_void_p(hwnd), WNDENUMPROC(child_callback), 0
            )
            return True

        user32.EnumWindows(WNDENUMPROC(_enum_callback), 0)
        return texts
    except Exception:
        return []


def _result(reason_key: str, texts: list[str], default_detail: str) -> dict[str, Any]:
    if reason_key:
        return {
            "matched": True,
            "reason_key": reason_key,
            "detail": " | ".join(texts[:4]) if texts else default_detail,
            "evidence_source": "window_text",
            "confidence": 1.0,
            "popup_confidence": 1.0,
            "texts": texts[:8],
        }
    return {
        "matched": False,
        "reason_key": "",
        "detail": "",
        "evidence_source": "window_text",
        "confidence": 0.0,
        "popup_confidence": 0.0,
        "texts": texts[:8],
    }


def inspect_captcha_window(texts: list[str]) -> dict[str, Any]:
    matched = is_captcha_window_texts(texts)
    return _result(CAPTCHA_REASON if matched else "", texts, "Roblox captcha challenge visible")


def inspect_verify_window(texts: list[str]) -> dict[str, Any]:
    """Lock (face/ID) outranks recovery (passkey/2FA)."""
    if is_locked_window_texts(texts):
        return _result(LOCKED_REASON, texts, "Roblox identity verification required")
    if is_recovery_window_texts(texts):
        return _result(RECOVERY_REASON, texts, "Roblox account recovery required")
    return _result("", texts, "")


def clear_challenge_suspicion(acc: Any) -> None:
    lock = getattr(acc, "_lock", None)
    if lock:
        with lock:
            acc._challenge_suspicion = None
    else:
        acc._challenge_suspicion = None


def note_sighting(acc: Any, reason_key: str, pid: int, now: float) -> tuple[str, float]:
    """Record a sighting for this challenge/PID; return (state, first_seen_at).

    state is "new" (restarts the window), "pending" (still inside
    CONFIRM_SECONDS) or "confirmed" (persisted long enough to hold).
    """
    pid_int = int(pid or 0)
    with acc._lock:
        current = getattr(acc, "_challenge_suspicion", None)
        if current and current[0] == reason_key and current[1] == pid_int:
            first_at = float(current[2] or 0.0)
            state = "confirmed" if now - first_at >= CONFIRM_SECONDS else "pending"
            return state, first_at
        acc._challenge_suspicion = (reason_key, pid_int, float(now))
        return "new", float(now)
