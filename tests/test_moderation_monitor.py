"""Hermetic tests for the background moderation monitor (no Win32, no network, no store)."""
from __future__ import annotations

import threading
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import runtime.maintenance.maintenance_moderation as maintenance_moderation
import services.guards.verify_guard as verify_guard
from runtime.maintenance.maintenance_moderation import (
    MaintenanceModerationMixin,
    _ModerationValidation,
)
from services.account.auth_gate import evaluate_account_auth_gate
from services.guards.ban_guard import (
    SUSPENDED_BLOCK_REASON,
    SUSPENDED_REASON,
    is_account_banned,
    is_banned_text,
    is_suspended_text,
)
from services.guards.captcha_guard import (
    CAPTCHA_BLOCK_REASON,
    CAPTCHA_REASON,
    is_account_captcha_required,
)
from services.guards.verify_guard import (
    LOCKED_BLOCK_REASON,
    LOCKED_REASON,
    RECOVERY_BLOCK_REASON,
    RECOVERY_REASON,
    is_account_locked,
    is_account_recovery,
)

MODERATED_403 = 'cookie validation failed (403) {"errors":[{"code":0,"message":"User is moderated"}]}'


def _make_account(**over):
    acc = SimpleNamespace(
        display_name="Iqujacdf",
        username="Iqujacdf",
        _config_username="Iqujacdf",
        cookie="fake-cookie",
        _lock=threading.RLock(),
        pid=None,
        runtime_generation=1,
        manual_status="",
        import_status="",
        last_error="",
        last_crash_reason="",
        last_recovery_reason="",
        recovery_status="",
        last_state_reason="",
        recovery_scheduled_at=0.0,
        session_checked=False,
        session_valid=False,
        session_wait_started_at=0.0,
        sync_runtime=lambda reason=None: None,
    )
    for key, value in over.items():
        setattr(acc, key, value)
    return acc


class _Harness(MaintenanceModerationMixin):
    def __init__(self, cfg=None):
        self._cfg = cfg or {}
        self._moderation_last_check = {}
        self._accounts = []
        self._workers = {}
        self._runtime_state = None
        self._state_mgr = None
        self._recovery = SimpleNamespace(failed=[])
        self._recovery.fail_account = lambda acc, reason, msg="": self._recovery.failed.append(
            (reason, msg)
        )
        self.banned = []
        self.locked = []
        self.audited = []

    def _apply_moderation_hold(self, acc, detail, suspended, source):
        self.banned.append((acc.display_name, detail, suspended, source))
        return True

    def _apply_moderation_locked_hold(self, acc, detail, source):
        self.locked.append((acc.display_name, detail, source))
        return True

    def _moderation_audit_hold(self, acc, label, reason, source):
        self.audited.append((label, reason, source))


class _RealLockHarness(MaintenanceModerationMixin):
    """Use the real locked-hold writer, with store persistence stubbed out."""

    def __init__(self):
        self._cfg = {}
        self._moderation_last_check = {}
        self._workers = {}
        self._runtime_state = None
        self._state_mgr = None
        self._recovery = SimpleNamespace(failed=[])
        self._recovery.fail_account = lambda acc, reason, msg="": self._recovery.failed.append(
            (reason, msg)
        )
        self.audited = []

    def _moderation_audit_hold(self, acc, label, reason, source):
        self.audited.append((label, reason, source))


def _validation(detail, meta=None, ok=False):
    return _ModerationValidation(
        ok=ok,
        detail=detail,
        meta=meta if meta is not None else {},
        cookie="fake-cookie",
        is_banned_text=is_banned_text,
        is_suspended_text=is_suspended_text,
    )


class ModerationLockedTests(unittest.TestCase):
    def setUp(self):
        self._orig_flog = maintenance_moderation.flog_kv
        self._orig_persist = verify_guard.persist_account_locked_status
        maintenance_moderation.flog_kv = lambda *a, **k: None
        verify_guard.persist_account_locked_status = lambda *a, **k: None

    def tearDown(self):
        maintenance_moderation.flog_kv = self._orig_flog
        verify_guard.persist_account_locked_status = self._orig_persist

    def test_moderated_403_resolves_to_locked_hold_not_banned(self):
        h = _Harness()
        acc = _make_account()
        with patch(
            "services.roblox.roblox_identity.resolve_moderated_dead_cookie",
            return_value=("locked", LOCKED_BLOCK_REASON, "Iqujacdf", "7333603427"),
        ) as resolve:
            result = h._moderation_result(
                acc,
                "iqujacdf",
                1000.0,
                _validation(MODERATED_403, {"is_banned": True, "banned": True}),
                "periodic",
            )
        self.assertTrue(result)
        self.assertTrue(resolve.called)
        self.assertEqual(h.banned, [])
        self.assertEqual(len(h.locked), 1)
        self.assertEqual(h.locked[0][2], "periodic")
        self.assertEqual(h._moderation_state()["iqujacdf"], 1000.0)

    def test_moderated_403_confirmed_banned_marks_banned(self):
        h = _Harness()
        acc = _make_account()
        with patch(
            "services.roblox.roblox_identity.resolve_moderated_dead_cookie",
            return_value=("banned", "Account banned (Roblox isBanned=true)", "Iqujacdf", "1"),
        ):
            result = h._moderation_result(
                acc,
                "iqujacdf",
                1000.0,
                _validation(MODERATED_403, {"is_banned": True}),
                "periodic",
            )
        self.assertTrue(result)
        self.assertEqual(h.locked, [])
        self.assertEqual(len(h.banned), 1)
        self.assertFalse(h.banned[0][2])

    def test_moderated_403_unresolved_does_not_mark_banned(self):
        h = _Harness()
        acc = _make_account()
        with patch(
            "services.roblox.roblox_identity.resolve_moderated_dead_cookie",
            return_value=(None, "", "Iqujacdf", ""),
        ):
            result = h._moderation_result(
                acc,
                "iqujacdf",
                1000.0,
                _validation(MODERATED_403, {"is_banned": True}),
                "periodic",
            )
        self.assertFalse(result)
        self.assertEqual(h.banned, [])
        self.assertEqual(h.locked, [])
        # Retry in 5 minutes instead of the full interval.
        self.assertEqual(h._moderation_state()["iqujacdf"], 1000.0 - 900.0 + 300.0)

    def test_explicit_ban_detail_does_not_call_resolver(self):
        h = _Harness()
        acc = _make_account()
        with patch(
            "services.roblox.roblox_identity.resolve_moderated_dead_cookie",
            side_effect=AssertionError("resolver should not run for an explicit ban"),
        ):
            result = h._moderation_result(
                acc,
                "iqujacdf",
                1000.0,
                _validation(
                    "cookie validation failed (403) Account banned (Roblox isBanned=true)",
                    {"is_banned": True},
                ),
                "periodic",
            )
        self.assertTrue(result)
        self.assertEqual(h.locked, [])
        self.assertEqual(len(h.banned), 1)

    def test_locked_hold_uses_clean_message_and_auth_gate_reports_locked(self):
        h = _RealLockHarness()
        acc = _make_account()
        result = h._apply_moderation_locked_hold(acc, MODERATED_403, source="periodic")
        self.assertTrue(result)
        self.assertTrue(is_account_locked(acc))
        self.assertFalse(is_account_banned(acc))
        self.assertEqual(acc.import_status, LOCKED_REASON)
        self.assertEqual(acc.last_crash_reason, LOCKED_REASON)
        self.assertEqual(acc.last_error, LOCKED_BLOCK_REASON)
        self.assertNotIn("moderated", acc.last_error.lower())
        self.assertEqual(evaluate_account_auth_gate(acc).reason_key, LOCKED_REASON)
        self.assertEqual(h._recovery.failed, [(LOCKED_REASON, LOCKED_BLOCK_REASON)])
        self.assertEqual(h.audited[0][0], "locked")

    def test_locked_hold_is_idempotent(self):
        h = _RealLockHarness()
        acc = _make_account(
            manual_status=LOCKED_BLOCK_REASON,
            import_status=LOCKED_REASON,
            last_error=LOCKED_BLOCK_REASON,
            last_crash_reason=LOCKED_REASON,
        )
        self.assertTrue(h._apply_moderation_locked_hold(acc, MODERATED_403, source="periodic"))
        self.assertEqual(h._recovery.failed, [])
        self.assertEqual(h.audited, [])


class ModerationCandidateTests(unittest.TestCase):
    def _candidate(self, acc, last=None, now=1000.0):
        h = _Harness()
        return h._moderation_candidate(acc, last or {}, now, 900.0)

    def test_skips_locked_account(self):
        acc = _make_account(
            manual_status=LOCKED_BLOCK_REASON,
            import_status=LOCKED_REASON,
            last_crash_reason=LOCKED_REASON,
        )
        self.assertTrue(is_account_locked(acc))
        self.assertFalse(self._candidate(acc))

    def test_skips_captcha_account(self):
        acc = _make_account(
            manual_status=CAPTCHA_BLOCK_REASON,
            import_status=CAPTCHA_REASON,
            last_crash_reason=CAPTCHA_REASON,
        )
        self.assertTrue(is_account_captcha_required(acc))
        self.assertFalse(self._candidate(acc))

    def test_skips_recovery_account(self):
        acc = _make_account(
            manual_status=RECOVERY_BLOCK_REASON,
            import_status=RECOVERY_REASON,
            last_crash_reason=RECOVERY_REASON,
        )
        self.assertTrue(is_account_recovery(acc))
        self.assertFalse(self._candidate(acc))

    def test_suspended_account_is_still_checked_so_it_can_clear(self):
        acc = _make_account(
            manual_status=SUSPENDED_BLOCK_REASON,
            import_status=SUSPENDED_REASON,
            last_crash_reason=SUSPENDED_REASON,
        )
        self.assertTrue(self._candidate(acc))

    def test_healthy_due_account_is_checked(self):
        acc = _make_account()
        self.assertTrue(self._candidate(acc, last={"iqujacdf": 100.0}, now=1000.0))
        self.assertFalse(self._candidate(acc, last={"iqujacdf": 500.0}, now=1000.0))

    def test_run_moderation_never_checks_locked_account(self):
        h = _Harness()
        locked = _make_account(
            manual_status=LOCKED_BLOCK_REASON,
            import_status=LOCKED_REASON,
            last_crash_reason=LOCKED_REASON,
        )
        h._accounts = [locked]
        checked = []
        h._run_moderation_check = lambda acc: checked.append(acc) or None
        h._run_moderation(None)
        self.assertEqual(checked, [])


if __name__ == "__main__":
    unittest.main()
