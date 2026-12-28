"""Hermetic tests for the Roblox auto-update failure/resume path.

No main.py import, no network, no filesystem, no real threads.
"""
import unittest

from services.executor.roblox_auto_update import (
    ExecutorUpdateState,
    RobloxAutoUpdateService,
    needs_roblox_update,
)

VERSION = "version-" + "a" * 32
NEXT_VERSION = "version-" + "b" * 32


class FakeOps:
    def __init__(self):
        self.config = {"roblox_auto_update_enabled": True}
        self.installed = [{"version": "version-" + "0" * 32}]
        self.farm_running = True
        self.start_results = [{"ok": False, "accepted": False, "msg": "blocked"}]
        self.job = {"active": False, "ok": False, "error": "boom"}
        self.job_active = False
        self.calls = []
        self.events = []
        self.service = None

    def cfg_get(self, key, default=False):
        return self.config.get(key, default)

    def list_installed(self):
        return list(self.installed)

    def is_job_active(self):
        return self.job_active

    def start_update(self, version):
        self.calls.append(("start_update", version))
        if len(self.start_results) > 1:
            return self.start_results.pop(0)
        return self.start_results[0]

    def kill_roblox(self):
        self.calls.append(("kill_roblox",))

    def wait_roblox_gone(self, timeout):
        self.calls.append(("wait_roblox_gone", timeout))
        return True

    def stop_farm(self):
        self.calls.append(("stop_farm",))
        self.farm_running = False

    def wait_job(self, timeout=600.0):
        self.calls.append(("wait_job",))
        return dict(self.job)

    def refresh_executor(self):
        self.calls.append(("refresh_executor",))
        return {"state": "compatible"}

    def resume_farm(self, reason):
        self.calls.append(("resume_farm", reason))
        if self.service is not None:
            self.service.state.clear_resume()
        self.farm_running = True
        return True

    def finish_success(self, resume, normalized):
        self.calls.append(("finish_success", resume, normalized))

    def is_farm_running(self):
        return self.farm_running

    def log(self, event, **fields):
        self.calls.append(("log", event))
        self.events.append(event)

    def count(self, name):
        return sum(1 for call in self.calls if call[0] == name)


def _sync_thread(target, args, name):
    target(*args)


def _service(ops=None, state=None, thread_factory=None):
    ops = ops or FakeOps()
    state = state or ExecutorUpdateState()
    svc = RobloxAutoUpdateService(
        ops,
        state=state,
        thread_factory=thread_factory or _sync_thread,
        sleep=lambda _seconds: None,
    )
    ops.service = svc
    return svc, ops, state


class TestNeedsUpdate(unittest.TestCase):
    def test_rules(self):
        self.assertFalse(needs_roblox_update("", []))
        self.assertTrue(needs_roblox_update(VERSION, []))
        self.assertFalse(needs_roblox_update(VERSION, [{"version": VERSION.upper()}]))
        self.assertTrue(
            needs_roblox_update(
                VERSION, [{"version": VERSION}, {"version": NEXT_VERSION}]
            )
        )


class TestFailureResume(unittest.TestCase):
    def test_rejected_update_resumes_running_farm(self):
        svc, ops, state = _service()
        started = svc.maybe_start("unknown", {"latest_version": VERSION})
        self.assertTrue(started)
        self.assertEqual(ops.count("start_update"), 3)
        self.assertEqual(ops.count("stop_farm"), 1)
        self.assertEqual(ops.count("resume_farm"), 1)
        self.assertIn(("resume_farm", "roblox_update_failed"), ops.calls)
        self.assertEqual(ops.count("refresh_executor"), 1)
        self.assertTrue(ops.farm_running)
        self.assertEqual(state.in_progress, "")
        self.assertEqual(state.failed_version, VERSION)
        self.assertFalse(state.resume_after_update)
        self.assertIn("auto_update_gave_up", ops.events)
        self.assertIn("auto_update_resume_after_failure", ops.events)

    def test_failed_update_does_not_restart_loop(self):
        svc, ops, state = _service()
        self.assertTrue(svc.maybe_start("unknown", {"latest_version": VERSION}))
        self.assertTrue(ops.farm_running)
        start_count = ops.count("start_update")
        stop_count = ops.count("stop_farm")
        resume_count = ops.count("resume_farm")

        # Same version polls again after the farm resumed: no new update job.
        for _ in range(3):
            self.assertFalse(
                svc.maybe_start("unknown", {"latest_version": VERSION})
            )
        self.assertEqual(ops.count("start_update"), start_count)
        self.assertEqual(ops.count("stop_farm"), stop_count)
        self.assertEqual(ops.count("resume_farm"), resume_count)
        self.assertTrue(ops.farm_running)
        self.assertEqual(state.failed_version, VERSION)
        self.assertIn("auto_update_skipped_failed", ops.events)

        # A newer version is allowed to start a new update.
        self.assertTrue(
            svc.maybe_start("unknown", {"latest_version": NEXT_VERSION})
        )
        self.assertEqual(
            [call for call in ops.calls if call[0] == "start_update"][-3][1],
            NEXT_VERSION,
        )
        self.assertEqual(ops.count("stop_farm"), stop_count + 1)
        self.assertEqual(state.failed_version, NEXT_VERSION)

    def test_job_failure_resumes_once_and_blocks_loop(self):
        ops = FakeOps()
        ops.start_results = [{"ok": True, "accepted": True}]
        svc, ops, state = _service(ops)
        self.assertTrue(svc.maybe_start("unknown", {"latest_version": VERSION}))
        self.assertEqual(ops.count("start_update"), 1)
        self.assertEqual(ops.count("wait_job"), 1)
        self.assertEqual(ops.count("resume_farm"), 1)
        self.assertTrue(ops.farm_running)
        self.assertEqual(state.failed_version, VERSION)
        self.assertEqual(state.in_progress, "")
        self.assertIn("auto_update_job_failed", ops.events)

        self.assertFalse(svc.maybe_start("unknown", {"latest_version": VERSION}))
        self.assertEqual(ops.count("start_update"), 1)
        self.assertEqual(ops.count("stop_farm"), 1)
        self.assertEqual(ops.count("resume_farm"), 1)

    def test_stopped_farm_stays_stopped_on_failure(self):
        ops = FakeOps()
        ops.farm_running = False
        svc, ops, state = _service(ops)
        self.assertTrue(svc.maybe_start("unknown", {"latest_version": VERSION}))
        self.assertEqual(ops.count("stop_farm"), 1)
        self.assertEqual(ops.count("resume_farm"), 0)
        self.assertFalse(ops.farm_running)
        self.assertEqual(state.failed_version, VERSION)
        self.assertFalse(state.resume_after_update)

    def test_paused_farm_resumes_on_failure(self):
        ops = FakeOps()
        ops.farm_running = False
        state = ExecutorUpdateState()
        state.set_resume(True)
        svc, ops, state = _service(ops, state=state)
        # maybe_start treats resume_after_update as the resume request.
        self.assertTrue(svc.maybe_start("unknown", {"latest_version": VERSION}))
        self.assertEqual(ops.count("resume_farm"), 1)
        self.assertTrue(ops.farm_running)

    def test_timeout_resumes_after_job_is_idle(self):
        ops = FakeOps()
        ops.start_results = [{"ok": True, "accepted": True}]
        ops.job = {"active": True, "ok": False}
        ops.job_active = False
        svc, ops, state = _service(ops)
        self.assertTrue(svc.maybe_start("unknown", {"latest_version": VERSION}))
        self.assertEqual(ops.count("resume_farm"), 1)
        self.assertIn(("resume_farm", "roblox_update_timeout"), ops.calls)
        self.assertEqual(state.failed_version, VERSION)
        self.assertEqual(state.in_progress, "")
        self.assertFalse(svc.maybe_start("unknown", {"latest_version": VERSION}))
        self.assertEqual(ops.count("resume_farm"), 1)

    def test_worker_error_resumes_farm(self):
        ops = FakeOps()

        def boom():
            raise RuntimeError("stop farm failed")

        ops.stop_farm = boom
        svc, ops, state = _service(ops)
        self.assertTrue(svc.maybe_start("unknown", {"latest_version": VERSION}))
        self.assertEqual(ops.count("resume_farm"), 1)
        self.assertTrue(ops.farm_running)
        self.assertEqual(state.in_progress, "")
        self.assertEqual(state.failed_version, VERSION)
        self.assertIn("auto_update_worker_failed", ops.events)

    def test_duplicate_poll_while_in_progress_starts_one_worker(self):
        jobs = []

        def capture(target, args, name):
            jobs.append((target, args))

        ops = FakeOps()
        svc, ops, state = _service(ops, thread_factory=capture)
        self.assertTrue(svc.maybe_start("unknown", {"latest_version": VERSION}))
        self.assertTrue(svc.maybe_start("unknown", {"latest_version": VERSION}))
        self.assertEqual(len(jobs), 1)
        self.assertEqual(ops.count("start_update"), 0)
        self.assertEqual(ops.count("stop_farm"), 0)
        self.assertEqual(state.in_progress, VERSION)

        jobs[0][0](*jobs[0][1])
        self.assertEqual(ops.count("start_update"), 3)
        self.assertEqual(ops.count("stop_farm"), 1)
        self.assertEqual(ops.count("resume_farm"), 1)
        self.assertEqual(state.in_progress, "")


class TestSuccessAndGuards(unittest.TestCase):
    def test_successful_update_finishes_without_failure_resume(self):
        ops = FakeOps()
        ops.start_results = [{"ok": True, "accepted": True}]
        ops.job = {"active": False, "ok": True, "msg": "Installed"}
        svc, ops, state = _service(ops)
        self.assertTrue(svc.maybe_start("unknown", {"latest_version": VERSION}))
        self.assertEqual(
            [call for call in ops.calls if call[0] == "finish_success"],
            [("finish_success", True, VERSION)],
        )
        self.assertEqual(ops.count("resume_farm"), 0)
        self.assertEqual(state.in_progress, "")
        self.assertEqual(state.failed_version, "")
        self.assertIn("auto_update_done", ops.events)

    def test_skip_events_and_disabled_config(self):
        svc, ops, _state = _service()
        self.assertFalse(
            svc.maybe_start("api_error", {"latest_version": VERSION})
        )
        self.assertFalse(
            svc.maybe_start("disabled", {"latest_version": VERSION})
        )
        ops.config["roblox_auto_update_enabled"] = False
        self.assertFalse(
            svc.maybe_start("unknown", {"latest_version": VERSION})
        )
        self.assertEqual(ops.count("start_update"), 0)
        self.assertEqual(ops.count("stop_farm"), 0)


if __name__ == "__main__":
    unittest.main()
