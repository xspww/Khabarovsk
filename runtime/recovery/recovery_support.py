from __future__ import annotations

import random
from typing import Any

from core import Account, flog, flog_kv
from runtime.recovery.recovery_policy import build_recovery_log_payload

RECOVERY_REASON_MESSAGES = {
    "pid_dead": "Disconnected - Roblox process disappeared (crashed or closed)",
    "not_responding": "Disconnected - Roblox is not responding",
    "network_drop": "Disconnected - network dropped",
    "launch_fail": "Launch failed - Roblox client did not start",
    "game_unavailable": "Game temporarily unavailable (update/shutdown) - retrying",
    "cookie_invalid": "Stopped - cookie invalid or expired",
    "cookie_missing": "Stopped - missing Roblox cookie",
    "banned": "Stopped - account banned (Roblox). Unmark to allow rejoin.",
    "captcha_required": "CAPTCHA required. Solve it manually, then click Resume or Reload Cookies.",
    "identity_locked": "Account locked - face/ID verification required. Verify manually, then click Resume.",
    "account_recovery": "Account recovery - passkey/2FA required. Complete recovery manually, then click Resume.",
    "max_fail": "Retry counters reset after fail limit - account stays active",
    "recovery_budget_exceeded": "Stopped - recovery circuit breaker tripped. Reload cookies or restart the account after reviewing failures.",
    "relaunch_loop": "Stopped - rapid Roblox relaunch loop detected",
    "watchdog_low_resource": "Disconnected - abnormal low CPU/RAM (watchdog kill)",
    "cookie_mismatch": "Stopped - cookie belongs to a different Roblox account. Reimport the correct cookie.",
    "process_crash": "Process crashed or disappeared",
    "watchdog_timeout": "Watchdog timeout - no process activity",
    "loading_freeze": "Loading freeze - no heartbeat during loading",
    "teleport_timeout": "Teleport timeout",
    "auth_failure": "Authentication failure",
    "server_full": "Server full",
    "connection_error": "Connection Error / Disconnected",
    "account_launched_elsewhere": "Session conflict (Error 273)",
    "session_conflict": "Session conflict (Error 273)",
    "unexpected_client_behavior": "Rejoining - Roblox disconnected (Error 268)",
    "idle_disconnect": "Rejoining - Roblox idle disconnect (Error 278)",
    "security_kick": "Rejoining - Roblox data session ended (Error 267)",
    "multi_roblox_guard_failed": "Stopped - Multi Roblox guard failed. Roblox closed another account while launching; restart RT after the guard is ready.",
}


def reset_recovery_counters(acc: Any) -> None:
    """Clear per-account retry/fail counters. Caller holds ``acc._lock``."""
    acc.retry_count = 0
    acc.fail_count = 0
    acc.launch_fail_count = 0
    acc.crash_retry_count = 0
    acc.network_retry_count = 0
    acc.session_retry_count = 0


def compute_backoff(attempt: int, base: int = 5, cap: int = 120) -> float:
    exp = base * (2 ** max(0, attempt - 1))
    jitter = random.uniform(0, 3)
    return min(exp + jitter, float(cap))


def log_hold(acc: Account, trigger: str, reason: str) -> None:
    """Single owner for hold logging.

    The evaluator used to reach this through the coordinator; it now
    uses this leaf directly.
    """
    flog(f"[RECOVERY] hold {acc.display_name}: trigger={trigger} reason={reason}")


def log_recovery_decision(event: str, acc: Account, reason: str, **fields: Any) -> None:
    """Single owner for recovery decision logging (leaf, no coordinator state)."""
    flog_kv("RECOVERY", event, **build_recovery_log_payload(event, acc, reason, fields))


def should_suppress_recovery_schedule(
    current: Any,
    due: float,
    generation: Any,
    runtime_generation: Any,
    command_generation: Any,
) -> bool:
    """Single owner for the schedule-dedupe predicate.

    Both the executor-hold park path and the normal schedule path used to
    repeat this check inline; the recovery decision now uses this one.
    """
    try:
        return bool(
            current
            and current.due_at <= due
            and current.recovery_generation == generation
            and current.runtime_generation == runtime_generation
            and current.command_generation == command_generation
        )
    except Exception:
        return False


def _persist_cookie_identity_status(
    acc: Account,
    cookie_username: str = "",
    cookie_user_id: str = "",
    cookie_mismatch: bool = True,
):
    try:
        from services.account.account_hybrid import ACCOUNT_STORE

        ACCOUNT_STORE.update_record(
            acc.username,
            {
                "cookie_username": str(cookie_username or getattr(acc, "cookie_username", "") or ""),
                "cookie_user_id": str(cookie_user_id or getattr(acc, "cookie_user_id", "") or ""),
                "cookie_mismatch": bool(cookie_mismatch),
                "import_status": "cookie_mismatch" if cookie_mismatch else "",
            },
        )
    except Exception as e:
        flog_kv("ACCOUNT_DATA", "cookie_identity_status_persist_failed", "warning", account=acc.display_name, error=e)


def _set_account_cookie_block(acc: Account, reason: str, cookie_username: str = ""):
    with acc._lock:
        if cookie_username:
            acc.cookie_username = str(cookie_username)
        acc.cookie_mismatch = True
        acc.session_checked = True
        acc.session_valid = False
        acc.manual_status = reason
        acc.last_error = reason
        acc.last_crash_reason = "cookie_mismatch"
    _persist_cookie_identity_status(acc, cookie_username=cookie_username or acc.cookie_username, cookie_mismatch=True)


def _clear_account_cookie_block(acc: Account):
    with acc._lock:
        acc.cookie_mismatch = False
        if acc.last_crash_reason == "cookie_mismatch":
            acc.last_crash_reason = ""
        if "cookie" in str(acc.manual_status or "").lower():
            acc.manual_status = ""
        if "cookie" in str(acc.last_error or "").lower():
            acc.last_error = ""
    _persist_cookie_identity_status(acc, cookie_username=acc.cookie_username, cookie_user_id=acc.cookie_user_id, cookie_mismatch=False)
