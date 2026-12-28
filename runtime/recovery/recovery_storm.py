from __future__ import annotations

import threading
import time
import zlib
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Any

from core import AccountState
from domain._util import config_bool as _bool
from domain._util import config_float as _float
from domain._util import config_int as _int

RECOVERY_STORM_STATES = {
    AccountState.CRASH,
    AccountState.NETWORK_LOST,
    AccountState.COOLDOWN,
    AccountState.QUEUED,
    AccountState.LAUNCHING,
    AccountState.VERIFY,
}


def _stable_jitter(account_key: str, reason: str, window: float) -> float:
    if window <= 0:
        return 0.0
    seed = f"{account_key}:{reason}".encode("utf-8", "ignore")
    return (zlib.crc32(seed) % 1000) / 1000.0 * window


@dataclass(frozen=True)
class RecoveryStormDecision:
    requested_delay: float
    delay_seconds: float
    reason: str
    active_recovery_count: int
    net_online: bool

    @property
    def delayed(self) -> bool:
        return self.delay_seconds > self.requested_delay + 0.05

    def to_log_fields(self) -> dict[str, Any]:
        return {
            "requested_delay": f"{self.requested_delay:.1f}",
            "delay": f"{self.delay_seconds:.1f}",
            "storm_reason": self.reason,
            "active_recovery_count": self.active_recovery_count,
            "net_online": self.net_online,
        }


def _storm_due(
    now: float,
    requested: float,
    cfg: dict[str, Any],
    active: int,
    account_key: str,
    reason: str,
    net_online: bool,
    next_due_at: float,
) -> tuple[float, str, float]:
    max_active = max(1, min(5, _int(cfg, "recovery_storm_max_active", 3)))
    spacing = min(2.0, max(0.0, _float(cfg, "recovery_storm_min_spacing_seconds", 5.0)))
    jitter_window = min(1.0, max(0.0, _float(cfg, "recovery_storm_jitter_seconds", 3.0)))
    outage_backoff = min(15.0, max(0.0, _float(cfg, "recovery_storm_outage_backoff_seconds", 30.0)))
    due_at = now + requested
    reason_key = "normal"
    if not net_online and outage_backoff > requested:
        due_at = max(due_at, now + outage_backoff)
        reason_key = "network_outage_backoff"
    if active >= max_active:
        over = active - max_active + 1
        due_at = max(due_at, now + spacing * over)
        reason_key = "max_active_recovery"
    if next_due_at > due_at:
        due_at = next_due_at
        reason_key = "global_spacing"
    delayed = due_at > now + requested + 0.05
    if delayed and jitter_window > 0:
        due_at += _stable_jitter(account_key, reason, jitter_window)
    return due_at, reason_key, spacing


class RecoveryStormController:
    def __init__(self, cfg: dict[str, Any], accounts: Iterable[Any], *, clock: Callable[[], float] | None = None):
        self._cfg = dict(cfg or {})
        self._accounts: list[Any] = list(accounts or [])
        # Late-bound default so tests can patch time.time after import.
        self._clock = time.time if clock is None else clock
        self._lock = threading.Lock()
        self._next_due_at = 0.0
        self._last_decision = RecoveryStormDecision(0.0, 0.0, "disabled", 0, True)

    def update_config(self, cfg: dict[str, Any]) -> None:
        with self._lock:
            self._cfg = dict(cfg or {})

    def set_accounts(self, accounts: Iterable[Any]) -> None:
        with self._lock:
            self._accounts = list(accounts or [])

    def enabled(self) -> bool:
        return _bool(self._cfg, "recovery_storm_enabled", True)

    def _active_recovery_count(self, accounts=None, excluding: Any = None) -> int:
        count = 0
        source = self._accounts if accounts is None else accounts
        for acc in source:
            if acc is excluding:
                continue
            state = getattr(acc, "state", None)
            desired = getattr(acc, "desired_state", AccountState.IN_GAME)
            inflight = bool(getattr(acc, "recovery_inflight", False))
            scheduled = bool(float(getattr(acc, "recovery_scheduled_at", 0.0) or 0.0) > 0.0)
            if desired == AccountState.IN_GAME and (state in RECOVERY_STORM_STATES or inflight or scheduled):
                count += 1
        return count

    def reserve_delay(self, account: Any, requested_delay: float, reason: str, *, net_online: bool = True) -> RecoveryStormDecision:
        requested = max(0.0, float(requested_delay or 0.0))
        with self._lock:
            cfg = dict(self._cfg)
            accounts = list(self._accounts)
            if not _bool(cfg, "recovery_storm_enabled", True):
                # Fast path: disabled keeps requested delay verbatim.
                decision = RecoveryStormDecision(requested, requested, "disabled", 0, bool(net_online))
                self._last_decision = decision
                return decision

            now = self._clock()
            # Drop stale global spacing from old outages so a far-future
            # _next_due_at cannot block new recoveries forever.
            if self._next_due_at and self._next_due_at < now:
                self._next_due_at = 0.0
            account_key = str(getattr(account, "_config_username", getattr(account, "username", "")) or "")
            active = self._active_recovery_count(accounts, excluding=account)
            due_at, reason_key, spacing = _storm_due(
                now,
                requested,
                cfg,
                active,
                account_key,
                reason,
                net_online,
                self._next_due_at,
            )
            delayed = due_at > now + requested + 0.05
            if delayed or reason_key != "normal":
                # Only chain global spacing when actually contended.
                # Idle recoveries (active=0, online) must not push _next_due_at
                # forward or every later rejoin pays +spacing for nothing.
                self._next_due_at = max(self._next_due_at, due_at) + spacing
            decision = RecoveryStormDecision(requested, max(0.0, due_at - now), reason_key, active, bool(net_online))
            self._last_decision = decision
            return decision

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            cfg = dict(self._cfg)
            accounts = list(self._accounts)
            next_due_at = float(self._next_due_at or 0.0)
            last_decision = self._last_decision
        # Count outside the lock, same result, shorter critical section.
        return {
            "enabled": _bool(cfg, "recovery_storm_enabled", True),
            "next_due_at": next_due_at,
            "active_recovery_count": self._active_recovery_count(accounts),
            "last_decision": last_decision.to_log_fields(),
        }
