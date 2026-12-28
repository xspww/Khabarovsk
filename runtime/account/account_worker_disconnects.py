from __future__ import annotations

import time
from typing import Any

from core import Account, flog
from services.process.process_service import ProcessManager, ProcessService


def _kill_not_responding(worker: Any, acc: Account, nr_timeout: Any) -> bool:
    flog(f"[WORKER] {acc.display_name} Not Responding for {nr_timeout}s -> force kill")
    pid_was = acc.pid
    with acc._lock:
        runtime_generation = acc.runtime_generation
    kill_result = ProcessService.safe_kill_bound_process(
        acc,
        worker.state_mgr,
        reason="not_responding_recover",
        expected_runtime_generation=runtime_generation,
    )
    if kill_result.get("reason") == "stale_runtime_generation":
        return True
    worker._not_responding_since = None
    with acc._lock:
        signal_generation = acc.runtime_generation
    worker.report_fault(
        "not_responding",
        f"PID={pid_was}",
        expected_runtime_generation=signal_generation,
    )
    return True


def _handle_not_responding(
    worker: Any,
    acc: Account,
    runtime_seconds: float,
    nr_timeout: Any,
) -> bool:
    if runtime_seconds <= 30:
        return False
    if not ProcessManager.is_not_responding(acc.pid):
        worker._not_responding_since = None
        return False
    if worker._not_responding_since is None:
        worker._not_responding_since = time.time()
        flog(
            f"[WORKER] {acc.display_name} Not Responding - will kill in {nr_timeout}s"
        )
        return False
    if time.time() - worker._not_responding_since < nr_timeout:
        return False
    return _kill_not_responding(worker, acc, nr_timeout)


def handle_in_game_process_checks(
    worker: Any, account: Account, runtime_seconds: float
) -> bool:
    return _handle_not_responding(
        worker,
        account,
        runtime_seconds,
        worker.cfg.get("not_responding_timeout", 30),
    )
