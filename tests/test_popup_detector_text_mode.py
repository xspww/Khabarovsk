"""Text-only popup inspection must keep working when a Roblox window has no rectangle."""
import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from runtime.popup_detector import popup_sampler
from runtime.popup_detector.popup_sampler import PopupWindowSampler, _visual_enabled


class _FakeUser32:
    def __init__(self, zero_rect=True):
        self.zero_rect = zero_rect

    def EnumWindows(self, callback, lparam):
        callback(4242, 0)
        return True

    def GetWindowThreadProcessId(self, hwnd, out):
        out._obj.value = 4242
        return True

    def GetWindowRect(self, hwnd, out):
        rect = out._obj
        if self.zero_rect:
            rect.left = rect.top = rect.right = rect.bottom = 0
        else:
            rect.left, rect.top, rect.right, rect.bottom = 10, 20, 810, 620
        return True

    def IsWindowVisible(self, hwnd):
        return True

    def IsIconic(self, hwnd):
        return False


def _windows_for_pid(zero_rect, env_value):
    fake = SimpleNamespace(user32=_FakeUser32(zero_rect))
    with patch.dict(os.environ, {"CRONUS_POPUP_VISUAL": env_value}), \
            patch.object(popup_sampler.ctypes, "windll", fake):
        return PopupWindowSampler().windows_for_pid(4242)


class TestVisualDefault(unittest.TestCase):
    def test_visual_is_off_when_env_unset(self):
        with patch.dict(os.environ, {"CRONUS_POPUP_VISUAL": ""}):
            self.assertFalse(_visual_enabled())

    def test_visual_can_be_opted_in(self):
        with patch.dict(os.environ, {"CRONUS_POPUP_VISUAL": "1"}):
            self.assertTrue(_visual_enabled())


class TestZeroRectWindow(unittest.TestCase):
    def test_zero_rect_window_survives_in_text_only_mode(self):
        windows = _windows_for_pid(zero_rect=True, env_value="")
        self.assertEqual(len(windows), 1)
        self.assertEqual(windows[0]["hwnd"], 4242)

    def test_zero_rect_window_is_dropped_in_visual_mode(self):
        windows = _windows_for_pid(zero_rect=True, env_value="1")
        self.assertEqual(windows, [])

    def test_normal_rect_window_survives_in_text_only_mode(self):
        windows = _windows_for_pid(zero_rect=False, env_value="")
        self.assertEqual(len(windows), 1)
        self.assertEqual(windows[0]["width"], 800)


if __name__ == "__main__":
    unittest.main()
