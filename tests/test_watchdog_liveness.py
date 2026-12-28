import unittest
from unittest.mock import patch

from core import AccountState
from runtime.maintenance.maintenance_liveness import (
    MaintenanceLivenessMixin,
    _JoiningSnapshot,
    _LivenessEvent,
    _PressureState,
    _should_clear_alive,
)


def _event(state: str, score: float) -> _LivenessEvent:
    return _LivenessEvent(
        state=state,
        score=score,
        validation={},
        reason_key="",
        cpu=0.0,
        ram=100.0,
        windows=0,
    )


def _snapshot(age: float, recovery_status: str = "") -> _JoiningSnapshot:
    return _JoiningSnapshot(
        state=AccountState.VERIFY,
        age=age,
        pid=1234,
        identity="id",
        browser_tracker_id="",
        runtime_generation=1,
        session_id="s",
        launch_nonce="n",
        transaction_id="t",
        recovery_status=recovery_status,
    )


class _Owner(MaintenanceLivenessMixin):
    def __init__(self):
        self.calls = []

    def _signal_launch_success(self, acc, snapshot, trigger):
        self.calls.append(("launch_success", trigger))

    def _emit_lua_wait_timeout(self, acc, snapshot, lua_timeout):
        self.calls.append(("lua_wait_timeout", lua_timeout))

    def _run_launch_failure(self, acc, snapshot):
        self.calls.append(("launch_failure", snapshot.state.name))


class TestShouldClearAlive(unittest.TestCase):
    def test_idle_score_three_counts_as_alive(self):
        pressure = _PressureState(None, None)
        self.assertTrue(_should_clear_alive(pressure, _event("idle", 3.0)))

    def test_suspect_frozen_does_not_clear(self):
        pressure = _PressureState(None, None)
        self.assertFalse(_should_clear_alive(pressure, _event("suspect_frozen", 3.0)))

    def test_pressure_blocks_clear(self):
        pressure = _PressureState({"hold": "captcha"}, None)
        self.assertFalse(_should_clear_alive(pressure, _event("alive", 6.0)))


class TestStaleVerifyRecovery(unittest.TestCase):
    def _run(self, lua_required: bool):
        owner = _Owner()
        with patch(
            "runtime.maintenance.maintenance_liveness._bound_game_alive",
            return_value=True,
        ), patch("runtime.maintenance.maintenance_liveness._log_stale_joining"):
            owner._recover_stale_verify(
                object(), _snapshot(age=100.0), 35.0, lua_required, 60.0
            )
        return owner.calls

    def test_lua_disabled_live_pid_is_launch_failure(self):
        calls = self._run(lua_required=False)
        self.assertEqual(calls, [("launch_failure", "VERIFY")])

    def test_lua_enabled_live_pid_reports_launch_success(self):
        calls = self._run(lua_required=True)
        self.assertEqual(calls, [("launch_success", "stale_joining_recovered")])


if __name__ == "__main__":
    unittest.main()
