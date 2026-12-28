"""Roblox client auto-update orchestration (executor compatibility monitor).

Keeps the state machine free of farm/http/installer imports so the failure
and resume paths can be tested with fake operations.
"""
from __future__ import annotations

import threading
import time
from typing import Any, Callable

SKIP_EVENTS = {"api_error", "disabled"}
RETRY_ATTEMPTS = 3
JOB_TIMEOUT_SECONDS = 600.0


def needs_roblox_update(latest: str, installed: list[dict[str, Any]]) -> bool:
    key = str(latest or "").strip().lower()
    if not key:
        return False
    if not installed:
        return True
    return any(
        str(item.get("version") or "").strip().lower() != key
        for item in installed
    )


class ExecutorUpdateState:
    """Shared flags between the tracker callbacks and the update worker."""

    def __init__(self) -> None:
        self.resume_after_update = False
        self.in_progress = ""
        # Latest version whose automatic update failed. Blocks an automatic
        # retry for the same version so a repeated poll cannot loop.
        self.failed_version = ""

    def set_resume(self, enabled: bool) -> None:
        self.resume_after_update = bool(enabled)

    def clear_resume(self) -> None:
        self.resume_after_update = False

    def begin(self, version: str) -> None:
        self.in_progress = version

    def finish(self, version: str) -> None:
        if str(version or "").strip().lower() == self.in_progress:
            self.in_progress = ""

    def mark_failed(self, version: str) -> None:
        self.failed_version = str(version or "").strip().lower()

    def clear_failed(self, version: str = "") -> None:
        key = str(version or "").strip().lower()
        if not key or key == self.failed_version:
            self.failed_version = ""


class RobloxAutoUpdateService:
    """Start, track, and resume automatic Roblox client updates.

    ``ops`` supplies the external effects: config, installed versions,
    installer calls, farm stop/resume, and logging.
    """

    def __init__(
        self,
        ops: Any,
        *,
        state: ExecutorUpdateState | None = None,
        thread_factory: Callable[..., Any] | None = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self.ops = ops
        self.state = state or ExecutorUpdateState()
        self._lock = threading.RLock()
        self._thread_factory = thread_factory or self._default_thread
        self._sleep = sleep
        self._clock = clock

    @staticmethod
    def _default_thread(
        target: Callable[..., Any], args: tuple, name: str
    ) -> threading.Thread:
        thread = threading.Thread(
            target=target, args=args, name=name, daemon=True
        )
        thread.start()
        return thread

    def maybe_start(self, event: str, payload: dict[str, Any]) -> bool:
        latest = str(payload.get("latest_version") or "").strip().lower()
        auto_update = bool(self.ops.cfg_get("roblox_auto_update_enabled", False))
        installed = self.ops.list_installed()
        if not (
            auto_update
            and needs_roblox_update(latest, installed)
            and event not in SKIP_EVENTS
        ):
            return False
        normalized = str(payload.get("latest_version") or "").strip()
        started = self.begin(latest, normalized)
        return started or bool(self.state.in_progress)

    def begin(self, latest: str, normalized: str) -> bool:
        latest_key = str(latest or "").strip().lower()
        with self._lock:
            if self.state.in_progress:
                return False
            if latest_key and latest_key == self.state.failed_version:
                self.ops.log("auto_update_skipped_failed", version=normalized)
                return False
            if latest_key and self.state.failed_version:
                self.state.clear_failed()
            self.state.begin(latest_key)
            # Resume only if the farm was running or was paused by the monitor.
            # A manually stopped farm must stay stopped (a poll must never
            # start the farm on its own).
            resume = (
                self.ops.is_farm_running()
                or self.state.resume_after_update
            )
        # Heavy stop/download work must not block the tracker poll thread.
        self._thread_factory(
            self.worker, (normalized, resume), "ExecutorAutoUpdate"
        )
        return True

    def worker(self, normalized: str, resume: bool) -> None:
        version = str(normalized or "").strip()
        version_key = version.lower()
        try:
            self.ops.log(
                "auto_update_worker_started", version=version, resume=resume
            )
            if resume:
                self.state.set_resume(True)
            self.ops.stop_farm()
            accepted, last_msg = self._start_with_retries(version)
            if not accepted:
                self.ops.log(
                    "auto_update_gave_up",
                    level="warning",
                    msg=last_msg,
                    version=version,
                )
                self.state.mark_failed(version_key)
                self.ops.refresh_executor()
                self._resume_after_failed_update(resume, "roblox_update_failed")
                return
            final_job = self.ops.wait_job()
            if final_job.get("active"):
                self.ops.log(
                    "auto_update_timeout", level="warning", version=version
                )
                self.state.mark_failed(version_key)
                self._thread_factory(
                    self._resume_when_install_idle,
                    (resume, "roblox_update_timeout"),
                    "ExecutorUpdateResume",
                )
                return
            if not final_job.get("ok", True):
                self.ops.log(
                    "auto_update_job_failed",
                    level="warning",
                    error=final_job.get("error") or final_job.get("msg"),
                    version=version,
                )
                self.state.mark_failed(version_key)
                self.ops.refresh_executor()
                self._resume_after_failed_update(resume, "roblox_update_failed")
                return
            self.ops.log(
                "auto_update_done",
                version=version,
                removed_old_versions=final_job.get("removed_old_versions", ""),
                msg=final_job.get("msg", ""),
            )
            with self._lock:
                self.state.clear_failed()
            self.ops.finish_success(resume, version)
        except Exception as exc:
            self.state.mark_failed(version_key)
            self.ops.log(
                "auto_update_worker_failed",
                level="warning",
                error=exc,
                version=version,
            )
            self._resume_after_failed_update(resume, "roblox_update_error")
        finally:
            with self._lock:
                self.state.finish(version)

    def _start_attempt(
        self, version: str, attempt: int
    ) -> tuple[bool, bool, str]:
        """Return (accepted, retry_after_kill, last_message)."""
        try:
            result = self.ops.start_update(version)
        except Exception as exc:
            self.ops.log(
                "auto_update_start_failed",
                level="warning",
                error=exc,
                attempt=attempt,
            )
            return False, False, str(exc)
        if isinstance(result, dict) and result.get("accepted"):
            return True, False, ""
        last_msg = str((result or {}).get("msg") or "install blocked")
        self.ops.log(
            "auto_update_blocked_retry",
            level="warning",
            msg=last_msg,
            attempt=attempt,
        )
        return False, True, last_msg

    def _start_with_retries(self, version: str) -> tuple[bool, str]:
        last_msg = ""
        for attempt in range(1, RETRY_ATTEMPTS + 1):
            accepted, retry_after_kill, last_msg = self._start_attempt(
                version, attempt
            )
            if accepted:
                return True, ""
            if not retry_after_kill:
                self._sleep(5)
                continue
            try:
                self.ops.kill_roblox()
            except Exception:
                "intentional: ignore exception"
            self.ops.wait_roblox_gone(15.0)
            self._sleep(5)
        return False, last_msg

    def _resume_after_failed_update(self, resume: bool, reason: str) -> None:
        # The farm was stopped before the install started. On failure, put it
        # back the way the user left it (a manually stopped farm stays stopped).
        if not (resume or self.state.resume_after_update):
            return
        self.ops.log("auto_update_resume_after_failure", reason=reason)
        self.ops.resume_farm(reason)

    def _resume_when_install_idle(self, resume: bool, reason: str) -> None:
        # Timeout path: the install job may still run. Wait until it ends so a
        # resumed farm cannot launch Roblox while old-version cleanup runs.
        deadline = self._clock() + JOB_TIMEOUT_SECONDS
        while self._clock() < deadline:
            try:
                if not self.ops.is_job_active():
                    break
            except Exception:
                break
            self._sleep(2.0)
        self._resume_after_failed_update(resume, reason)
