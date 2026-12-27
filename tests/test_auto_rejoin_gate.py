"""Auto Rejoin gate, config defaults, and counter-reset helper tests."""
import threading
import unittest
from types import SimpleNamespace

from core import AccountState
from domain.account_model import Account
from runtime.recovery.recovery_guard_net import RecoveryGuardNetMixin
from runtime.recovery.recovery_reports import RecoveryReportsMixin
from runtime.recovery.recovery_storm import RecoveryStormController
from runtime.recovery.recovery_support import reset_recovery_counters
from runtime.recovery.recovery_txn import RecoveryTxnMixin


def _make_account(username="u1"):
    acc = Account(username=username)
    acc.desired_state = AccountState.IN_GAME
    acc.state = AccountState.READY
    return acc


class _FakeQueue:
    def __init__(self):
        self.pushed = []

    def push(self, acc, **kwargs):
        self.pushed.append((acc.username, kwargs))


class _FakeScheduler:
    def __init__(self):
        self.scheduled = []
        self.cancelled = []

    def get(self, key):
        return None

    def schedule_once(self, key, fn, **kwargs):
        self.scheduled.append((key, kwargs))

    def cancel(self, key, reason=""):
        self.cancelled.append((key, reason))


class _Harness(RecoveryTxnMixin, RecoveryReportsMixin, RecoveryGuardNetMixin):
    def __init__(self, cfg):
        self._cfg = dict(cfg)
        self._stop = threading.Event()
        self._closed = False
        self._queue = _FakeQueue()
        self._scheduler = _FakeScheduler()
        self._storm = RecoveryStormController(cfg, [])
        self._net = SimpleNamespace(is_online=lambda: True)
        self._state_mgr = SimpleNamespace(
            transition=self._transition,
            set_cooldown=self._set_cooldown,
            set_recovery=self._set_recovery,
        )
        self._runtime_state = self._state_mgr
        self._bus = SimpleNamespace(emit=lambda *a, **k: None)
        self.decisions = []
        self.persisted = 0
        self.evaluated = []
        self.released = []

    def _transition(self, acc, state, **kwargs):
        acc.state = state
        return True

    def _set_cooldown(self, acc, until, reason=""):
        acc.cooldown_until = until

    def _set_recovery(self, acc, status=None, reason=None, inflight=None):
        if status is not None:
            acc.recovery_status = status
        if reason is not None:
            acc.last_recovery_reason = reason
        if inflight is not None:
            acc.recovery_inflight = inflight

    def _log_recovery_decision(self, event, acc, reason, **fields):
        self.decisions.append((event, reason, fields))

    def _release_recovery_owner(self, *args, **kwargs):
        self.released.append((args, kwargs))

    def _persist_runtime(self, **kwargs):
        self.persisted += 1

    def request_evaluate(self, acc, trigger="", force_restart=False):
        self.evaluated.append((acc.username, trigger, force_restart))
        return True


class AutoRejoinGateTests(unittest.TestCase):
    def test_disabled_blocks_automatic_triggers_without_log_spam(self):
        h = _Harness({"auto_rejoin": False})
        acc = _make_account()

        for reason in (
            "recover:pid_dead",
            "pid_dead",
            "launch_fail",
            "game_unavailable",
            "periodic_reconcile",
            "periodic_reconcile:queue_repair",
            "queue_timeout",
            "auto_close_cycle",
            "network_restored",
            "multi_roblox_guard_self_heal_requeue",
            "session_retry",
            "relaunch_loop",
            "lua_rejoin_requested",
            "same_server_blocked",
            "farm_start:transient_failed_revive",
        ):
            self.assertFalse(h._auto_rejoin_reason_allowed(reason), reason)

        h._queue_account(acc, "periodic_reconcile")
        h._queue_account(acc, "periodic_reconcile")
        h._schedule_cooldown(acc, 5.0, "pid_dead", "recover:pid_dead")
        h._schedule_recovery(acc, 5.0, "queue_timeout")

        self.assertEqual(h._queue.pushed, [])
        self.assertEqual(h._scheduler.scheduled, [])
        self.assertEqual(acc.recovery_status, "disabled")
        self.assertEqual(acc.last_recovery_reason, "auto_rejoin_disabled")
        self.assertFalse(acc.recovery_inflight)
        self.assertEqual(len(h.decisions), 2)
        self.assertEqual(h.persisted, 1)

    def test_disabled_still_allows_start_manual_and_startup_waits(self):
        h = _Harness({"auto_rejoin": False})
        acc = _make_account()

        for reason in (
            "farm_start",
            "farm_start:queue_repair",
            "initial_boot",
            "cookie_validated",
            "cookie_validation_retry",
            "account_unfinished",
            "manual_resume",
            "manual_resume:transient_failed_revive",
            "force_rejoin:transient_failed_revive",
            "force_rejoin",
            "recover:force_rejoin",
            "game_changed",
            "moderation_cleared",
            "wait_session_check",
            "queue_slot_wait",
        ):
            self.assertTrue(h._auto_rejoin_reason_allowed(reason), reason)

        h._queue_account(acc, "farm_start")
        self.assertEqual(len(h._queue.pushed), 1)
        self.assertEqual(h._queue.pushed[0][0], "u1")

    def test_enabled_allows_automatic_rejoin_and_network_restore(self):
        h = _Harness({"auto_rejoin": True})
        acc = _make_account()
        acc.state = AccountState.NETWORK_LOST
        acc.recovery_status = "network_lost"

        h._queue_account(acc, "periodic_reconcile")
        self.assertEqual(len(h._queue.pushed), 1)

        acc.state = AccountState.NETWORK_LOST
        acc.recovery_status = "network_lost"
        h.on_network_restored([acc])
        self.assertEqual(h.evaluated, [("u1", "network_restored", True)])

    def test_on_network_restored_skips_reset_and_force_restart_when_disabled(self):
        h = _Harness({"auto_rejoin": False})
        acc = _make_account()
        acc.state = AccountState.NETWORK_LOST
        acc.recovery_status = "network_lost"
        acc.cooldown_until = 999.0

        h.on_network_restored([acc])

        self.assertEqual(h.evaluated, [])
        self.assertEqual(h._scheduler.cancelled, [])
        self.assertEqual(acc.recovery_status, "network_lost")
        self.assertEqual(acc.cooldown_until, 999.0)

    def test_maybe_revive_transient_failed_respects_auto_rejoin_off(self):
        h = _Harness({"auto_rejoin": False})
        acc = _make_account()
        acc.state = AccountState.FAILED
        acc.last_crash_reason = "recovery_budget_exceeded"
        acc.last_recovery_reason = "recovery_budget_exceeded"
        acc.last_recovery_at = 1.0
        acc.fail_count = 3

        self.assertFalse(h.maybe_revive_transient_failed(acc, trigger="farm_start"))
        self.assertEqual(acc.state, AccountState.FAILED)
        self.assertEqual(acc.fail_count, 3)


class AutoRejoinDefaultsAndHelpersTests(unittest.TestCase):
    def test_storm_controller_default_enabled_matches_config_store(self):
        storm = RecoveryStormController({}, [])
        self.assertTrue(storm.enabled())
        self.assertTrue(storm.snapshot()["enabled"])

    def test_budget_fallback_matches_config_store(self):
        h = _Harness({"recovery_budget_enabled": True})
        acc = _make_account()
        acc.recovery_budget_attempts = [100.0] * 8
        reason = h._record_recovery_budget_attempt(acc, "pid_dead", "crash", 101.0)
        self.assertIn("8/8", reason)

    def test_reset_recovery_counters_clears_all_buckets(self):
        acc = _make_account()
        acc.retry_count = 1
        acc.fail_count = 2
        acc.launch_fail_count = 3
        acc.crash_retry_count = 4
        acc.network_retry_count = 5
        acc.session_retry_count = 6

        reset_recovery_counters(acc)

        self.assertEqual(
            (
                acc.retry_count,
                acc.fail_count,
                acc.launch_fail_count,
                acc.crash_retry_count,
                acc.network_retry_count,
                acc.session_retry_count,
            ),
            (0, 0, 0, 0, 0, 0),
        )


if __name__ == "__main__":
    unittest.main()
