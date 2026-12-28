"""Roblox version pin: START request handling and URI launch behavior."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi import HTTPException

from api_routes.runtime_routes import (
    _apply_requested_roblox_version,
    _restore_roblox_version,
)
from services.roblox import roblox_http


class _FakeInstaller:
    def __init__(self, versions):
        self._versions = versions

    def list_installed(self):
        return [{"version": version} for version in self._versions]


class _FakeCtx:
    def __init__(self, versions):
        self.roblox_installer = _FakeInstaller(versions)


class TestApplyRequestedVersion(unittest.TestCase):
    def setUp(self):
        self._old_pin = roblox_http.get_selected_roblox_version()
        roblox_http.set_selected_roblox_version("")

    def tearDown(self):
        roblox_http.set_selected_roblox_version(self._old_pin)

    def test_plain_start_keeps_pin(self):
        roblox_http.set_selected_roblox_version("version-" + "a" * 32)
        ctx = _FakeCtx(["version-" + "a" * 32])
        self.assertIsNone(_apply_requested_roblox_version(ctx, {}))
        self.assertEqual(
            roblox_http.get_selected_roblox_version(), "version-" + "a" * 32
        )

    def test_explicit_empty_clears_pin(self):
        old = "version-" + "a" * 32
        roblox_http.set_selected_roblox_version(old)
        ctx = _FakeCtx([old])
        previous = _apply_requested_roblox_version(ctx, {"roblox_version": ""})
        self.assertEqual(previous, old)
        self.assertEqual(roblox_http.get_selected_roblox_version(), "")
        _restore_roblox_version(previous)
        self.assertEqual(roblox_http.get_selected_roblox_version(), old)

    def test_installed_version_sets_pin(self):
        version = "version-" + "b" * 32
        ctx = _FakeCtx([version])
        _apply_requested_roblox_version(ctx, {"roblox_version": version})
        self.assertEqual(roblox_http.get_selected_roblox_version(), version)

    def test_missing_version_rejected(self):
        ctx = _FakeCtx([])
        with self.assertRaises(HTTPException) as caught:
            _apply_requested_roblox_version(
                ctx, {"roblox_version": "version-" + "c" * 32}
            )
        self.assertEqual(caught.exception.status_code, 400)

    def test_invalid_version_rejected(self):
        ctx = _FakeCtx([])
        with self.assertRaises(HTTPException) as caught:
            _apply_requested_roblox_version(ctx, {"roblox_version": "not-a-version"})
        self.assertEqual(caught.exception.status_code, 400)


class TestOpenRobloxUriPin(unittest.TestCase):
    def setUp(self):
        self._old_pin = roblox_http.get_selected_roblox_version()

    def tearDown(self):
        roblox_http.set_selected_roblox_version(self._old_pin)

    def test_missing_pinned_version_raises_without_fallback(self):
        roblox_http.set_selected_roblox_version("version-" + "d" * 32)
        opened = []
        with (
            patch.object(roblox_http, "_roblox_version_exe", return_value=""),
            patch.object(roblox_http.os, "startfile", lambda uri: opened.append(uri), create=True),
        ):
            with self.assertRaises(RuntimeError):
                roblox_http.open_roblox_uri("roblox-player://x")
        self.assertEqual(opened, [])

    def test_pinned_version_launches_its_exe(self):
        version = "version-" + "e" * 32
        roblox_http.set_selected_roblox_version(version)
        calls = []
        with (
            patch.object(roblox_http, "_roblox_version_exe", return_value="C:/rbx.exe"),
            patch.object(roblox_http.subprocess, "Popen", lambda args, **kw: calls.append(args)),
        ):
            roblox_http.open_roblox_uri("roblox-player://x")
        self.assertEqual(calls, [["C:/rbx.exe", "roblox-player://x"]])

    def test_unpinned_launch_uses_default_handler(self):
        roblox_http.set_selected_roblox_version("")
        opened = []
        with patch.object(roblox_http.os, "startfile", lambda uri: opened.append(uri), create=True):
            roblox_http.open_roblox_uri("roblox-player://x")
        self.assertEqual(opened, ["roblox-player://x"])

    def test_real_version_folder_resolves_exe(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "Roblox"
            version = "version-" + "f" * 32
            vdir = root / "Versions" / version
            vdir.mkdir(parents=True)
            exe = vdir / "RobloxPlayerBeta.exe"
            exe.write_text("x")
            with patch.object(roblox_http, "_roblox_roots", return_value=[root]):
                self.assertEqual(roblox_http._roblox_version_exe(version), str(exe))


if __name__ == "__main__":
    unittest.main()
