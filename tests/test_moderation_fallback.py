"""Hermetic tests for unresolved 403 "User is moderated" in import and worker."""
from __future__ import annotations

import threading
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import runtime.account.account_worker as account_worker
import services.guards.ban_guard as ban_guard
import services.guards.verify_guard as verify_guard
from runtime.account.account_worker import AccountWorker
from services.account.account_hybrid import AccountDataStore
from services.guards.ban_guard import BANNED_BLOCK_REASON
from services.guards.verify_guard import LOCKED_BLOCK_REASON, LOCKED_REASON

MODERATED_403 = 'HTTP 403 {"errors":[{"code":0,"message":"User is moderated"}]}'
FAKE_LINE = "Iqujacdf:_|WARNING:-FAKE-TOKEN"


def _locked_validator(_cookie):
    return False, "", MODERATED_403, {"is_banned": True, "banned": True}


def _make_store(existing=None):
    store = AccountDataStore.__new__(AccountDataStore)
    store.read_records = lambda include_cookies=False: [dict(r) for r in (existing or [])]
    written = []
    store.write_records = lambda records: written.extend(records)
    return store, written


class _FakeOwner:
    def __init__(self):
        self.signals = []

    def handle_runtime_signal(self, acc, signal, reason, payload=None):
        self.signals.append((signal, reason, payload))


def _make_account():
    return SimpleNamespace(
        display_name="Iqujacdf",
        username="Iqujacdf",
        _config_username="Iqujacdf",
        cookie="fake-cookie",
        _lock=threading.RLock(),
    )


class ImportModerationFallbackTests(unittest.TestCase):
    def test_unresolved_moderation_does_not_import_banned(self):
        existing = [
            {
                "username": "Iqujacdf",
                "manual_status": LOCKED_BLOCK_REASON,
                "import_status": LOCKED_REASON,
            }
        ]
        store, written = _make_store(existing)
        with patch(
            "services.roblox.roblox_identity.resolve_moderated_dead_cookie",
            return_value=(None, "", "Iqujacdf", ""),
        ):
            result = store.import_cookie_lines([FAKE_LINE], validator=_locked_validator)
        self.assertNotIn("banned", result)
        self.assertEqual(result["imported"], 0)
        # The existing Locked record is kept unchanged.
        self.assertEqual(len(written), 1)
        self.assertEqual(written[0]["import_status"], LOCKED_REASON)
        self.assertEqual(written[0]["manual_status"], LOCKED_BLOCK_REASON)
        self.assertEqual(len(result["errors"]), 1)
        self.assertIn("moderation check unavailable - not imported, try again", result["errors"][0])

    def test_resolver_exception_does_not_import_banned(self):
        store, written = _make_store()
        with patch(
            "services.roblox.roblox_identity.resolve_moderated_dead_cookie",
            side_effect=RuntimeError("network down"),
        ):
            result = store.import_cookie_lines([FAKE_LINE], validator=_locked_validator)
        self.assertNotIn("banned", result)
        self.assertEqual(written, [])
        self.assertIn("moderation check unavailable - not imported, try again", result["errors"][0])

    def test_confirmed_ban_still_imports_banned(self):
        store, written = _make_store()
        with patch(
            "services.roblox.roblox_identity.resolve_moderated_dead_cookie",
            return_value=("banned", "Account banned (Roblox isBanned=true)", "Iqujacdf", "1"),
        ):
            result = store.import_cookie_lines([FAKE_LINE], validator=_locked_validator)
        self.assertEqual(result.get("banned"), 1)
        self.assertEqual(len(written), 1)
        self.assertEqual(written[0]["manual_status"], BANNED_BLOCK_REASON)

    def test_confirmed_lock_still_imports_locked(self):
        store, written = _make_store()
        with patch(
            "services.roblox.roblox_identity.resolve_moderated_dead_cookie",
            return_value=("locked", LOCKED_BLOCK_REASON, "Iqujacdf", "7333603427"),
        ):
            result = store.import_cookie_lines([FAKE_LINE], validator=_locked_validator)
        self.assertEqual(result.get("locked"), 1)
        self.assertEqual(len(written), 1)
        self.assertEqual(written[0]["import_status"], LOCKED_REASON)
        self.assertEqual(written[0]["manual_status"], LOCKED_BLOCK_REASON)
        self.assertEqual(written[0]["cookie_user_id"], "7333603427")


class WorkerModerationFallbackTests(unittest.TestCase):
    def setUp(self):
        self._orig = (
            account_worker.flog,
            account_worker.flog_kv,
            account_worker.set_account_locked_hold,
            ban_guard.set_account_banned_hold,
        )
        self.locked_holds = []
        self.banned_holds = []
        account_worker.flog = lambda *a, **k: None
        account_worker.flog_kv = lambda *a, **k: None
        account_worker.set_account_locked_hold = (
            lambda acc, detail="", source="", runtime_writer=None: self.locked_holds.append(
                (detail, source)
            )
        )
        ban_guard.set_account_banned_hold = (
            lambda acc, detail="", source="", runtime_writer=None: self.banned_holds.append(
                (detail, source)
            )
        )
        self.worker = AccountWorker.__new__(AccountWorker)
        self.worker.state_mgr = None
        self.owner = _FakeOwner()
        self.worker.runtime_owner = self.owner
        self.acc = _make_account()

    def tearDown(self):
        (
            account_worker.flog,
            account_worker.flog_kv,
            account_worker.set_account_locked_hold,
            ban_guard.set_account_banned_hold,
        ) = self._orig

    def test_unresolved_moderation_returns_retry_without_hold(self):
        with patch(
            "services.roblox.roblox_identity.resolve_moderated_dead_cookie",
            return_value=(None, "", "Iqujacdf", ""),
        ):
            retry = self.worker._handle_cookie_failure(self.acc, MODERATED_403)
        self.assertTrue(retry)
        self.assertEqual(self.banned_holds, [])
        self.assertEqual(self.locked_holds, [])
        self.assertEqual(self.owner.signals, [])

    def test_resolver_exception_returns_retry_without_hold(self):
        with patch(
            "services.roblox.roblox_identity.resolve_moderated_dead_cookie",
            side_effect=RuntimeError("network down"),
        ):
            retry = self.worker._handle_cookie_failure(self.acc, MODERATED_403)
        self.assertTrue(retry)
        self.assertEqual(self.banned_holds, [])
        self.assertEqual(self.locked_holds, [])

    def test_confirmed_ban_applies_banned_hold(self):
        with patch(
            "services.roblox.roblox_identity.resolve_moderated_dead_cookie",
            return_value=("banned", "Account banned (Roblox isBanned=true)", "Iqujacdf", "1"),
        ):
            retry = self.worker._handle_cookie_failure(self.acc, MODERATED_403)
        self.assertFalse(retry)
        self.assertEqual(self.locked_holds, [])
        self.assertEqual(len(self.banned_holds), 1)
        self.assertEqual(self.banned_holds[0][1], "cookie_validation")

    def test_confirmed_lock_applies_clean_locked_hold(self):
        with patch(
            "services.roblox.roblox_identity.resolve_moderated_dead_cookie",
            return_value=("locked", LOCKED_BLOCK_REASON, "Iqujacdf", "7333603427"),
        ):
            retry = self.worker._handle_cookie_failure(self.acc, MODERATED_403)
        self.assertFalse(retry)
        self.assertEqual(self.banned_holds, [])
        self.assertEqual(self.locked_holds, [(LOCKED_BLOCK_REASON, "cookie_validation")])
        self.assertNotIn("moderated", self.locked_holds[0][0].lower())
        self.assertEqual(self.owner.signals[0][:2], ("fatal", LOCKED_REASON))

    def test_cookie_loop_retries_unresolved_moderation_then_accepts(self):
        responses = [
            (False, "", MODERATED_403, False),
            (True, "Iqujacdf", "", False),
        ]
        recorded = []
        retries = []
        accepted = []

        self.worker._stop_event = threading.Event()
        self.worker._wait_for_network = lambda: True
        self.worker._validate_cookie = lambda cookie: responses.pop(0)
        self.worker._record_cookie_failure = lambda acc, transient: recorded.append(transient)
        self.worker._retry_cookie_validation = lambda acc, attempt, detail: retries.append(
            (attempt, detail)
        )
        self.worker._accept_cookie = lambda acc, username: accepted.append(username) or True
        with patch(
            "services.roblox.roblox_identity.resolve_moderated_dead_cookie",
            return_value=(None, "", "Iqujacdf", ""),
        ):
            ok = self.worker._validate_cookie_loop(self.acc)
        self.assertTrue(ok)
        self.assertEqual(recorded, [False, True])
        self.assertEqual(len(retries), 1)
        self.assertEqual(accepted, ["Iqujacdf"])
        self.assertEqual(self.banned_holds, [])
        self.assertEqual(self.locked_holds, [])


if __name__ == "__main__":
    unittest.main()
