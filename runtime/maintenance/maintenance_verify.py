from __future__ import annotations

import time
from typing import Any

from core import flog_kv
from runtime.maintenance import challenge_detector
from services.guards.verify_guard import (
    LOCKED_BLOCK_REASON,
    LOCKED_REASON,
    RECOVERY_BLOCK_REASON,
    RECOVERY_REASON,
    is_account_locked,
    is_account_recovery,
    set_account_locked_hold,
    set_account_recovery_hold,
)
from services.process.process_service import ProcessService

_VERIFY_HOLD_META = {
    LOCKED_REASON: (LOCKED_BLOCK_REASON, "LOCKED", "Roblox identity verification visible"),
    RECOVERY_REASON: (RECOVERY_BLOCK_REASON, "RECOVERY", "Roblox account recovery visible"),
}


def _log_verify_probe_failure(acc: Any, pid: int, source: str, exc: Exception) -> None:
    flog_kv("VERIFY", "timeout_probe_failed", "warning", account=acc.display_name, pid=pid, source=source, error=str(exc))


def _probe_verify(acc: Any, pid: int, source: str) -> dict[str, Any] | None:
    try:
        found = challenge_detector.inspect_verify_window(challenge_detector.read_window_texts(pid))
    except Exception as exc:
        _log_verify_probe_failure(acc, pid, source, exc)
        return None
    return found if found.get("matched") else None


def detect_and_hold_verify(owner: Any, acc: Any, pid: int, source: str) -> bool:
    if not pid:
        return False
    found = _probe_verify(acc, pid, source)
    if found is None:
        return False
    return handle_watchdog_verify(owner, acc, pid, found, require_confirm=False)


def _confirm_verify_hold(acc: Any, pid: int, reason_key: str, detail: str, log_scope: str, now: float) -> bool:
    state, first_at = challenge_detector.note_sighting(acc, reason_key, pid, now)
    if state == "confirmed":
        return False
    confirm_seconds = f"{challenge_detector.CONFIRM_SECONDS:.1f}"
    if state == "new":
        flog_kv(log_scope, "verify_suspected_waiting_confirm", "warning", account=acc.display_name, pid=pid,
                confirm_seconds=confirm_seconds, detail=detail)
        return True
    flog_kv(log_scope, "verify_confirm_pending", "warning", account=acc.display_name, pid=pid,
            elapsed=f"{now - first_at:.1f}", confirm_seconds=confirm_seconds, detail=detail)
    return True


def _close_verify_process(owner: Any, acc: Any, verify_pid: int, verify_runtime_generation: int, log_scope: str) -> None:
    if verify_pid and hasattr(owner._state_mgr, "clear_process_binding"):
        kill_result = ProcessService.safe_kill_bound_process(
            acc, owner._state_mgr, reason="verify_hold", expected_runtime_generation=verify_runtime_generation, increment_generation=False,
        )
        flog_kv(log_scope, "account_process_closed", "warning", account=acc.display_name, pid=verify_pid,
                killed=bool(kill_result.get("killed")), kill_reason=kill_result.get("reason", ""))
        return
    flog_kv(log_scope, "account_process_close_skipped", "warning", account=acc.display_name,
            pid=verify_pid or "", reason="missing_bound_pid" if not verify_pid else "state_manager_unavailable")


def _apply_verify_hold(
    owner: Any,
    acc: Any,
    pid: int,
    dialog: dict[str, Any],
    detail: str,
    reason_key: str,
    verify_pid: int,
    verify_runtime_generation: int,
) -> None:
    block_reason, log_scope, _default_detail = _VERIFY_HOLD_META[reason_key]
    already = is_account_locked(acc) if reason_key == LOCKED_REASON else is_account_recovery(acc)
    if not already:
        flog_kv("WATCHDOG", "verify_dialog_hold", "warning", account=acc.display_name, pid=pid,
                confidence=f"{float(dialog.get('popup_confidence', dialog.get('confidence', 0.0)) or 0.0):.2f}",
                source=dialog.get("evidence_source", ""), detail=detail, reason=reason_key)
    if reason_key == LOCKED_REASON:
        set_account_locked_hold(acc, detail, source="watchdog_popup", runtime_writer=owner._state_mgr)
    else:
        set_account_recovery_hold(acc, detail, source="watchdog_popup", runtime_writer=owner._state_mgr)
    challenge_detector.clear_challenge_suspicion(acc)
    _close_verify_process(owner, acc, verify_pid, verify_runtime_generation, log_scope)
    if hasattr(owner._recovery, "fail_account"):
        owner._recovery.fail_account(acc, reason_key, block_reason)


def handle_watchdog_verify(owner: Any, acc: Any, pid: int, dialog: dict[str, Any], *, require_confirm: bool = True) -> bool:
    reason_key = str(dialog.get("reason_key") or "")
    if reason_key not in _VERIFY_HOLD_META:
        return False
    _block_reason, log_scope, default_detail = _VERIFY_HOLD_META[reason_key]
    detail = str(dialog.get("detail") or "").strip() or default_detail
    now = time.time()
    with acc._lock:
        verify_pid = acc.pid
        verify_runtime_generation = acc.runtime_generation

    if require_confirm and _confirm_verify_hold(acc, pid, reason_key, detail, log_scope, now):
        return False

    _apply_verify_hold(owner, acc, pid, dialog, detail, reason_key, verify_pid, verify_runtime_generation)
    return True
