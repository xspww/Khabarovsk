from __future__ import annotations

import time
from typing import Any

from core import flog_kv
from runtime.maintenance import challenge_detector
from services.guards.captcha_guard import (
    CAPTCHA_BLOCK_REASON,
    CAPTCHA_REASON,
    is_account_captcha_required,
    set_account_captcha_hold,
)
from services.process.process_service import ProcessService


def _log_captcha_probe_failure(acc: Any, pid: int, source: str, exc: Exception) -> None:
    flog_kv(
        "CAPTCHA",
        "timeout_probe_failed",
        "warning",
        account=acc.display_name,
        pid=pid,
        source=source,
        error=str(exc),
    )


def _probe_captcha(acc: Any, pid: int, source: str) -> dict[str, Any] | None:
    try:
        found = challenge_detector.inspect_captcha_window(challenge_detector.read_window_texts(pid))
    except Exception as exc:
        _log_captcha_probe_failure(acc, pid, source, exc)
        return None
    return found if found.get("matched") else None


def detect_and_hold_captcha(owner: Any, acc: Any, pid: int, source: str) -> bool:
    if not pid:
        return False
    found = _probe_captcha(acc, pid, source)
    if found is None:
        return False
    # Stuck account (Lua silent past the timeout): a captcha is the likely
    # cause, so hold immediately instead of waiting for confirmation.
    return handle_watchdog_captcha(owner, acc, pid, found, require_confirm=False)


def _confirm_captcha_hold(acc: Any, pid: int, detail: str, now: float) -> bool:
    state, first_at = challenge_detector.note_sighting(acc, CAPTCHA_REASON, pid, now)
    if state == "confirmed":
        return False
    confirm_seconds = f"{challenge_detector.CONFIRM_SECONDS:.1f}"
    if state == "new":
        flog_kv(
            "CAPTCHA",
            "captcha_suspected_waiting_confirm",
            "warning",
            account=acc.display_name,
            pid=pid,
            confirm_seconds=confirm_seconds,
            detail=detail,
        )
        return True
    flog_kv(
        "CAPTCHA",
        "captcha_confirm_pending",
        "warning",
        account=acc.display_name,
        pid=pid,
        elapsed=f"{now - first_at:.1f}",
        confirm_seconds=confirm_seconds,
        detail=detail,
    )
    return True


def _close_captcha_process(owner: Any, acc: Any, captcha_pid: int, captcha_runtime_generation: int) -> None:
    if captcha_pid and hasattr(owner._state_mgr, "clear_process_binding"):
        kill_result = ProcessService.safe_kill_bound_process(
            acc,
            owner._state_mgr,
            reason="captcha_hold",
            expected_runtime_generation=captcha_runtime_generation,
            increment_generation=False,
        )
        flog_kv(
            "CAPTCHA",
            "account_process_closed",
            "warning",
            account=acc.display_name,
            pid=captcha_pid,
            killed=bool(kill_result.get("killed")),
            kill_reason=kill_result.get("reason", ""),
        )
        return
    flog_kv(
        "CAPTCHA",
        "account_process_close_skipped",
        "warning",
        account=acc.display_name,
        pid=captcha_pid or "",
        reason="missing_bound_pid" if not captcha_pid else "state_manager_unavailable",
    )


def _apply_captcha_hold(
    owner: Any,
    acc: Any,
    pid: int,
    dialog: dict[str, Any],
    detail: str,
    captcha_pid: int,
    captcha_runtime_generation: int,
) -> None:
    if not is_account_captcha_required(acc):
        flog_kv(
            "WATCHDOG",
            "captcha_dialog_hold",
            "warning",
            account=acc.display_name,
            pid=pid,
            confidence=f"{float(dialog.get('popup_confidence', dialog.get('confidence', 0.0)) or 0.0):.2f}",
            source=dialog.get("evidence_source", ""),
            detail=detail,
        )
    set_account_captcha_hold(acc, detail, source="watchdog_popup", runtime_writer=owner._state_mgr)
    challenge_detector.clear_challenge_suspicion(acc)
    _close_captcha_process(owner, acc, captcha_pid, captcha_runtime_generation)
    if hasattr(owner._recovery, "fail_account"):
        owner._recovery.fail_account(acc, CAPTCHA_REASON, CAPTCHA_BLOCK_REASON)


def handle_watchdog_captcha(owner: Any, acc: Any, pid: int, dialog: dict[str, Any], *, require_confirm: bool = True) -> bool:
    """Hold the account and close the game once a captcha is confirmed.

    Returns True when the account was put on captcha hold. With
    ``require_confirm=True`` (periodic watchdog) the sighting must persist on
    the same bound PID for CONFIRM_SECONDS; stuck-account paths pass False.
    """
    detail = str(dialog.get("detail") or "").strip() or "Roblox Security verification CAPTCHA visible"
    now = time.time()
    with acc._lock:
        captcha_pid = acc.pid
        captcha_runtime_generation = acc.runtime_generation

    if require_confirm and _confirm_captcha_hold(acc, pid, detail, now):
        return False

    _apply_captcha_hold(owner, acc, pid, dialog, detail, captcha_pid, captcha_runtime_generation)
    return True
