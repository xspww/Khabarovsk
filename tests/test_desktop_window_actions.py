import unittest
from types import SimpleNamespace

from desktop.webview_window import (
    _dispatch_window_action,
    _refresh_title_status,
    _resync_page_state,
)


class _FakeWindow:
    def __init__(self, maximized: bool = False) -> None:
        self.maximized = maximized
        self.calls: list[str] = []

    def isMaximized(self) -> bool:
        return self.maximized

    def showMinimized(self) -> None:
        self.calls.append("minimize")

    def showNormal(self) -> None:
        self.maximized = False
        self.calls.append("normal")

    def showMaximized(self) -> None:
        self.maximized = True
        self.calls.append("maximized")

    def close(self) -> None:
        self.calls.append("close")


class _FakeView:
    def __init__(self, ready: bool = True) -> None:
        self.is_ready = ready
        self.scripts: list[str] = []

    def evaluate_js(self, script: str) -> None:
        self.scripts.append(script)


class TestWindowActions(unittest.TestCase):
    def test_minimize_and_close_dispatch_to_window(self) -> None:
        window = _FakeWindow()
        self.assertTrue(_dispatch_window_action(window, "minimize"))
        self.assertTrue(_dispatch_window_action(window, "close"))
        self.assertEqual(window.calls, ["minimize", "close"])

    def test_toggle_maximize_flips_state(self) -> None:
        window = _FakeWindow()
        self.assertTrue(_dispatch_window_action(window, "toggle-maximize"))
        self.assertTrue(window.maximized)
        self.assertEqual(window.calls, ["maximized"])
        self.assertTrue(_dispatch_window_action(window, "TOGGLE-MAXIMIZE"))
        self.assertFalse(window.maximized)
        self.assertEqual(window.calls, ["maximized", "normal"])

    def test_unknown_action_and_missing_window_are_ignored(self) -> None:
        window = _FakeWindow()
        self.assertFalse(_dispatch_window_action(window, "bogus"))
        self.assertFalse(_dispatch_window_action(window, ""))
        self.assertFalse(_dispatch_window_action(None, "close"))
        self.assertEqual(window.calls, [])


class TestTitleBarPageSync(unittest.TestCase):
    def _runtime(self, running: bool = False) -> SimpleNamespace:
        return SimpleNamespace(
            farm=SimpleNamespace(running=running),
            shutting_down=False,
            title_running=running,
            page_resync=False,
            app_qt=SimpleNamespace(quit=lambda: None),
        )

    def test_resync_sends_maximized_and_running_to_titlebar(self) -> None:
        view = _FakeView()
        window = _FakeWindow(maximized=True)
        _resync_page_state(view, window, self._runtime(running=True))
        self.assertEqual(len(view.scripts), 1)
        script = view.scripts[0]
        self.assertIn("'cronus-maximized', true", script)
        self.assertIn("setRunning(true)", script)

    def test_refresh_only_sends_running_when_state_changes(self) -> None:
        view = _FakeView()
        window = _FakeWindow()
        runtime = self._runtime(running=False)
        _refresh_title_status(view, window, runtime)
        self.assertEqual(view.scripts, [])
        runtime.farm.running = True
        _refresh_title_status(view, window, runtime)
        self.assertEqual(len(view.scripts), 1)
        self.assertIn("setRunning(true)", view.scripts[0])
        self.assertTrue(runtime.title_running)
        _refresh_title_status(view, window, runtime)
        self.assertEqual(len(view.scripts), 1)

    def test_page_resync_flag_refreshes_both_states_on_timer_tick(self) -> None:
        view = _FakeView()
        window = _FakeWindow(maximized=True)
        runtime = self._runtime(running=True)
        runtime.page_resync = True
        _refresh_title_status(view, window, runtime)
        self.assertFalse(runtime.page_resync)
        self.assertEqual(len(view.scripts), 1)
        self.assertIn("'cronus-maximized', true", view.scripts[0])
        self.assertIn("setRunning(true)", view.scripts[0])

    def test_not_ready_view_skips_js(self) -> None:
        view = _FakeView(ready=False)
        window = _FakeWindow(maximized=True)
        _resync_page_state(view, window, self._runtime(running=True))
        _refresh_title_status(view, window, self._runtime(running=False))
        self.assertEqual(view.scripts, [])


if __name__ == "__main__":
    unittest.main()
