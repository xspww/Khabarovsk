"""Canonical user-facing Farm start/stop messages.

One string per event, shared by the API payload, the console, and the
status stream. Keep this module pure so it can be imported anywhere.
"""
from __future__ import annotations


def start_message(total: int, launchable: int, blocked: int = 0) -> str:
    total_n = max(0, int(total or 0))
    launchable_n = max(0, int(launchable or 0))
    blocked_n = max(0, int(blocked or 0))
    msg = f"Farm started: {launchable_n}/{total_n} launchable"
    if blocked_n:
        msg += f"; {blocked_n} blocked"
    return msg


def stop_message() -> str:
    return "Farm stopped"
