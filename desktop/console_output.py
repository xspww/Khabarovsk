from __future__ import annotations

import os
import re
import sys
import threading
from collections.abc import Callable, Iterable
from typing import Any

COLOR_RESET = "\x1b[0m"
ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
WRITE_LOCK = threading.RLock()
LIVE_ROW_ACTIVE = False


def enable_virtual_terminal(stream: Any = None) -> bool:
    stream = stream or sys.stdout
    if not getattr(stream, "isatty", lambda: False)():
        return False
    if os.name != "nt":
        return True
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)
        if handle in (0, -1):
            return False
        mode = ctypes.c_uint32()
        if not kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            return False
        return bool(kernel32.SetConsoleMode(handle, mode.value | 0x0004))
    except Exception:
        return False
def color_requested() -> bool:
    requested = os.environ.get("CRONUS_CONSOLE_COLOR", "").strip().lower()
    return requested in {"1", "true", "yes", "on"}
def paint(text: str, color: str, *, enabled: bool) -> str:
    return f"{color}{text}{COLOR_RESET}" if color and enabled else text
def paint_when(text: str, color: str, enabled: Callable[[], bool]) -> str:
    return paint(text, color, enabled=bool(enabled()))
def visible_len(text: str) -> int:
    return len(ANSI_RE.sub("", str(text)))
def _ascii_safe(message: Any, replacements: dict[str, str] | None = None) -> str:
    safe = str(message)
    for old, new in (replacements or {}).items():
        safe = safe.replace(old, new)
    return safe.encode("ascii", "replace").decode("ascii")
def write_line(message: Any = "", replacements: dict[str, str] | None = None) -> None:
    global LIVE_ROW_ACTIVE
    with WRITE_LOCK:
        if LIVE_ROW_ACTIVE:
            try:
                sys.stdout.write("\n")
                sys.stdout.flush()
            except Exception:
                "intentional: ignore exception"
            LIVE_ROW_ACTIVE = False
        try:
            print(message, flush=True)
        except UnicodeEncodeError:
            try:
                print(_ascii_safe(message, replacements), flush=True)
            except Exception:
                "intentional: ignore exception"
        except Exception:
            "intentional: ignore exception"
def write_inline(message: Any = "", replacements: dict[str, str] | None = None, spinner_frames: Iterable[str] = ()) -> None:
    with WRITE_LOCK:
        try:
            sys.stdout.write(str(message))
            sys.stdout.flush()
        except UnicodeEncodeError:
            try:
                safe_message = str(message)
                for frame in spinner_frames:
                    safe_message = safe_message.replace(frame, "*")
                sys.stdout.write(_ascii_safe(safe_message, replacements))
                sys.stdout.flush()
            except Exception:
                "intentional: ignore exception"
        except Exception:
            "intentional: ignore exception"


def clear_screen() -> None:
    try:
        os.system("cls" if os.name == "nt" else "clear")
    except Exception:
        "intentional: ignore exception"


def _stream_is_tty(stream: Any) -> bool:
    try:
        return bool(getattr(stream, "isatty", lambda: False)())
    except Exception:
        return False


def _console_encoding(kernel32: Any) -> str:
    try:
        codepage = int(kernel32.GetConsoleOutputCP() or 0)
        return f"cp{codepage}" if codepage > 0 else "utf-8"
    except Exception:
        return "utf-8"


def _rebind_console_streams(kernel32: Any) -> None:
    # Match the console codepage (not UTF-8) so non-ASCII output keeps
    # the same encode-error fallback path as a normal launch.
    encoding = _console_encoding(kernel32)
    for stream_name in ("stdout", "stderr"):
        try:
            setattr(sys, stream_name, open("CONOUT$", "w", encoding=encoding))  # noqa: SIM115 - console redirect lives for process lifetime
        except Exception:
            "intentional: ignore exception"


def _attach_console() -> bool:
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        try:
            kernel32.FreeConsole()
        except Exception:
            "intentional: ignore exception"
        if not kernel32.AllocConsole():
            return False
        _rebind_console_streams(kernel32)
        return True
    except Exception:
        return False


def reattach_console_if_redirected() -> bool:
    """Recreate a visible console when stdout was redirected at launch.

    Updates applied by a pre-fix updater boot the new build with
    stdout/stderr redirected into a log file, leaving the whole session
    with a dead terminal until a manual restart. When that is detected,
    detach and allocate a fresh console, then rebind the standard streams
    to it so farm output is visible again. Returns True when a new
    console was attached.
    """
    if os.name != "nt":
        return False
    if _stream_is_tty(sys.stdout):
        return False
    return _attach_console()
