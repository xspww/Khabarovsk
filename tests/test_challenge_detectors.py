"""Hermetic tests for the captcha / verify challenge detectors (no Win32, no network)."""
from __future__ import annotations

import threading
import time
import unittest
from types import SimpleNamespace

import runtime.maintenance.challenge_detector as challenge_detector
import runtime.maintenance.maintenance_captcha as maintenance_captcha
import runtime.maintenance.maintenance_liveness as maintenance_liveness
import runtime.maintenance.maintenance_verify as maintenance_verify
import services.guards.captcha_guard as captcha_guard
import services.guards.verify_guard as verify_guard
from core import AccountState
from domain.block_reasons import LOCKED_BLOCK_REASON
from runtime.maintenance.maintenance_liveness import MaintenanceLivenessMixin, _WatchdogConfig, _WatchdogContext


class _FakeWriter:
    def __init__(self):
        self.recovery = []

    def set_recovery(self, account, status="", reason="", inflight=None):
        self.recovery.append((status, reason))
        account.recovery_status = status
        account.last_recovery_reason = reason

    def set_cooldown(self, account, until, reason=""):
        pass


class _FakeRecovery:
    def __init__(self):
        self.failed = []

    def fail_account(self, acc, reason, msg=""):
        self.failed.append(reason)


def _make_account(**over):
    acc = SimpleNamespace(
        display_name="acc",
        username="acc",
        _config_username="acc",
        _lock=threading.RLock(),
        state=AccountState.IN_GAME,
        desired_state=AccountState.IN_GAME,
        pid=4242,
        runtime_generation=1,
        liveness_suspect_since=0.0,
        in_game_since=0.0,
        last_activity_at=0.0,
        recovery_inflight=False,
        recovery_status="",
        manual_status="",
        import_status="",
        last_error="",
        last_crash_reason="",
        last_recovery_reason="",
        last_state_reason="",
        recovery_scheduled_at=0.0,
        session_checked=False,
        session_valid=False,
        session_wait_started_at=0.0,
        retry_count=0,
        fail_count=0,
        launch_fail_count=0,
        crash_retry_count=0,
        network_retry_count=0,
        session_retry_count=0,
        runtime=SimpleNamespace(last_error="", recovery_reason="", recovery_active=False),
        sync_runtime=lambda reason=None: None,
        _challenge_suspicion=None,
    )
    for key, value in over.items():
        setattr(acc, key, value)
    return acc


class _PatchedGuards(unittest.TestCase):
    def setUp(self):
        self._orig = (
            maintenance_captcha.flog_kv,
            maintenance_verify.flog_kv,
            captcha_guard.persist_account_captcha_status,
            verify_guard.persist_account_locked_status,
            verify_guard.persist_account_recovery_status,
        )
        maintenance_captcha.flog_kv = lambda *a, **k: None
        maintenance_verify.flog_kv = lambda *a, **k: None
        captcha_guard.persist_account_captcha_status = lambda *a, **k: None
        verify_guard.persist_account_locked_status = lambda *a, **k: None
        verify_guard.persist_account_recovery_status = lambda *a, **k: None

    def tearDown(self):
        (
            maintenance_captcha.flog_kv,
            maintenance_verify.flog_kv,
            captcha_guard.persist_account_captcha_status,
            verify_guard.persist_account_locked_status,
            verify_guard.persist_account_recovery_status,
        ) = self._orig


class SuspicionStateTests(unittest.TestCase):
    def test_sighting_needs_persistence_on_same_pid_and_reason(self):
        acc = _make_account()
        self.assertEqual(challenge_detector.note_sighting(acc, "captcha_required", 4242, 1000.0),
                         ("new", 1000.0))
        self.assertEqual(challenge_detector.note_sighting(acc, "captcha_required", 4242, 1005.0)[0],
                         "pending")
        self.assertEqual(challenge_detector.note_sighting(acc, "captcha_required", 4242, 1015.0)[0],
                         "confirmed")
        # Different PID or different challenge restarts the window.
        self.assertEqual(challenge_detector.note_sighting(acc, "captcha_required", 9999, 1020.0)[0],
                         "new")
        self.assertEqual(challenge_detector.note_sighting(acc, "captcha_required", 9999, 1030.0)[0],
                         "pending")
        self.assertEqual(challenge_detector.note_sighting(acc, "identity_locked", 9999, 1031.0)[0],
                         "new")

    def test_clear_resets_state(self):
        acc = _make_account(_challenge_suspicion=("captcha_required", 4242, 1000.0))
        challenge_detector.clear_challenge_suspicion(acc)
        self.assertIsNone(acc._challenge_suspicion)


class StaleSuspicionTests(_PatchedGuards):
    def test_skipped_account_clears_suspicion(self):
        acc = _make_account(
            state=AccountState.READY,
            _challenge_suspicion=(captcha_guard.CAPTCHA_REASON, 4242, 100.0),
        )
        host = MaintenanceLivenessMixin.__new__(MaintenanceLivenessMixin)
        host._workers = {}
        ctx = _WatchdogContext(
            now=time.time(),
            config=_WatchdogConfig(60, 180, 90, 0.9, 8, False, 6144.0, 30.0),
            net_online=True,
            lua_required_now=False,
        )
        host._watchdog_one_account(acc, ctx)
        self.assertIsNone(acc._challenge_suspicion)

    def test_hold_clears_captcha_suspicion(self):
        acc = _make_account(_challenge_suspicion=(captcha_guard.CAPTCHA_REASON, 4242, 123.0))
        owner = SimpleNamespace(_state_mgr=_FakeWriter(), _recovery=_FakeRecovery())
        dialog = {"detail": "captcha challenge", "evidence_source": "test"}
        self.assertTrue(maintenance_captcha.handle_watchdog_captcha(
            owner, acc, 4242, dialog, require_confirm=False))
        self.assertIsNone(acc._challenge_suspicion)
        self.assertEqual(acc.import_status, captcha_guard.CAPTCHA_REASON)

    def test_hold_clears_verify_suspicion(self):
        acc = _make_account(_challenge_suspicion=(verify_guard.LOCKED_REASON, 4242, 123.0))
        owner = SimpleNamespace(_state_mgr=_FakeWriter(), _recovery=_FakeRecovery())
        dialog = {"detail": "face scan", "reason_key": verify_guard.LOCKED_REASON,
                  "evidence_source": "test"}
        self.assertTrue(maintenance_verify.handle_watchdog_verify(
            owner, acc, 4242, dialog, require_confirm=False))
        self.assertIsNone(acc._challenge_suspicion)


class GuardStatusTests(_PatchedGuards):
    def test_locked_and_recovery_holds_write_their_reason_status(self):
        writer = _FakeWriter()
        acc = _make_account()
        verify_guard.set_account_locked_hold(acc, "face scan needed", source="watchdog_popup",
                                             runtime_writer=writer)
        self.assertEqual(writer.recovery[-1], (verify_guard.LOCKED_REASON, "watchdog_popup"))

        writer2 = _FakeWriter()
        acc2 = _make_account()
        verify_guard.set_account_recovery_hold(acc2, "passkey needed", source="watchdog_popup",
                                               runtime_writer=writer2)
        self.assertEqual(writer2.recovery[-1], (verify_guard.RECOVERY_REASON, "watchdog_popup"))

    def test_clear_locked_hold_clears_verify_suspicion(self):
        acc = _make_account(
            manual_status=LOCKED_BLOCK_REASON,
            import_status=verify_guard.LOCKED_REASON,
            last_crash_reason=verify_guard.LOCKED_REASON,
            last_recovery_reason=verify_guard.LOCKED_REASON,
            _challenge_suspicion=(verify_guard.LOCKED_REASON, 4242, 500.0),
        )
        self.assertTrue(verify_guard.clear_account_locked_hold(acc))
        self.assertIsNone(acc._challenge_suspicion)


class WatchdogGuardTickTests(_PatchedGuards):
    def _run_guard(self, texts, calls):
        reads = []
        orig = (challenge_detector.read_window_texts,
                maintenance_liveness.handle_watchdog_captcha,
                maintenance_liveness.handle_watchdog_verify)
        challenge_detector.read_window_texts = lambda pid: (reads.append(pid), list(texts))[1]
        maintenance_liveness.handle_watchdog_captcha = (
            lambda owner, acc, pid, dialog, **kw: calls.append(("captcha", dialog["reason_key"])) or True
        )
        maintenance_liveness.handle_watchdog_verify = (
            lambda owner, acc, pid, dialog, **kw: calls.append(("verify", dialog["reason_key"])) or True
        )
        try:
            acc = _make_account()
            result = MaintenanceLivenessMixin._watchdog_guard_challenges(SimpleNamespace(), acc, 4242)
            return result, reads, acc
        finally:
            (challenge_detector.read_window_texts,
             maintenance_liveness.handle_watchdog_captcha,
             maintenance_liveness.handle_watchdog_verify) = orig

    def test_captcha_match_reads_windows_once(self):
        calls = []
        result, reads, _acc = self._run_guard(["arkose captcha challenge"], calls)
        self.assertTrue(result)
        self.assertEqual(len(reads), 1)
        self.assertEqual(calls, [("captcha", captcha_guard.CAPTCHA_REASON)])

    def test_locked_match_reads_windows_once(self):
        calls = []
        result, reads, _acc = self._run_guard(["face scan required"], calls)
        self.assertTrue(result)
        self.assertEqual(len(reads), 1)
        self.assertEqual(calls, [("verify", verify_guard.LOCKED_REASON)])

    def test_no_match_reads_windows_once_and_clears_suspicion(self):
        calls = []
        acc = _make_account(_challenge_suspicion=(captcha_guard.CAPTCHA_REASON, 4242, 10.0))
        reads = []
        orig = challenge_detector.read_window_texts
        challenge_detector.read_window_texts = lambda pid: (reads.append(pid), [])[1]
        try:
            result = MaintenanceLivenessMixin._watchdog_guard_challenges(SimpleNamespace(), acc, 4242)
        finally:
            challenge_detector.read_window_texts = orig
        self.assertFalse(result)
        self.assertEqual(len(reads), 1)
        self.assertEqual(calls, [])
        self.assertIsNone(acc._challenge_suspicion)


class WindowOnlyProbeTests(_PatchedGuards):
    def test_stuck_account_probes_never_call_cookie_validator(self):
        import services.roblox.roblox_validation as roblox_validation

        called = []

        def forbidden_validator(*a, **k):
            called.append(a)
            raise AssertionError("network probe must not run on the maintenance thread")

        orig_validator = roblox_validation.validate_cookie_details
        orig_read = challenge_detector.read_window_texts
        roblox_validation.validate_cookie_details = forbidden_validator
        challenge_detector.read_window_texts = lambda pid: []
        try:
            acc = _make_account(cookie="tok")
            owner = SimpleNamespace(_state_mgr=_FakeWriter(), _recovery=_FakeRecovery())
            self.assertFalse(maintenance_captcha.detect_and_hold_captcha(owner, acc, 4242, "test"))
            self.assertFalse(maintenance_verify.detect_and_hold_verify(owner, acc, 4242, "test"))
        finally:
            roblox_validation.validate_cookie_details = orig_validator
            challenge_detector.read_window_texts = orig_read
        self.assertEqual(called, [])

    def test_window_match_holds_without_network(self):
        orig_read = challenge_detector.read_window_texts
        try:
            challenge_detector.read_window_texts = lambda pid: ["arkose captcha challenge"]
            acc = _make_account()
            owner = SimpleNamespace(_state_mgr=_FakeWriter(), _recovery=_FakeRecovery())
            self.assertTrue(maintenance_captcha.detect_and_hold_captcha(owner, acc, 4242, "test"))
            self.assertEqual(acc.import_status, captcha_guard.CAPTCHA_REASON)

            challenge_detector.read_window_texts = lambda pid: ["face scan required"]
            acc2 = _make_account()
            self.assertTrue(maintenance_verify.detect_and_hold_verify(owner, acc2, 4242, "test"))
            self.assertEqual(acc2.import_status, verify_guard.LOCKED_REASON)
        finally:
            challenge_detector.read_window_texts = orig_read


if __name__ == "__main__":
    unittest.main()
