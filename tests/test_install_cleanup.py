"""Tests for old-version cleanup (filesystem, no Roblox needed)."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from services.roblox.roblox_install_manager import (
    REQUIRED_INSTALL_DIRS,
    ROBLOX_EXE,
    RobloxInstallManager,
    _install_status_payload,
)


def _mgr():
    return RobloxInstallManager(
        guard_running=lambda: False,
        roblox_running=lambda: False,
        logger=lambda _msg: None,
    )


class TestRemoveOldVersions(unittest.TestCase):
    def test_keeps_current_removes_old(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "Roblox"
            versions = root / "Versions"
            (versions / "version-new").mkdir(parents=True)
            (versions / "version-old").mkdir(parents=True)
            (versions / "not-a-version").mkdir(parents=True)
            (versions / "version-old" / "file.txt").write_text("x")
            mgr = _mgr()
            mgr._safe_roblox_root = lambda _p: True  # type: ignore[method-assign]
            removed = mgr.remove_old_versions("version-new", roots=[root])
            self.assertEqual(removed, 1)
            self.assertTrue((versions / "version-new").is_dir())
            self.assertFalse((versions / "version-old").exists())
            self.assertTrue((versions / "not-a-version").is_dir())

    def test_missing_versions_dir(self):
        with TemporaryDirectory() as tmp:
            mgr = _mgr()
            self.assertEqual(mgr.remove_old_versions("version-new", roots=[Path(tmp) / "Roblox"]), 0)

    def test_case_insensitive_keep(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "Roblox"
            versions = root / "Versions"
            (versions / "Version-New").mkdir(parents=True)
            (versions / "version-old").mkdir(parents=True)
            mgr = _mgr()
            mgr._safe_roblox_root = lambda _p: True  # type: ignore[method-assign]
            self.assertEqual(mgr.remove_old_versions("version-new", roots=[root]), 1)
            self.assertTrue((versions / "Version-New").is_dir())


def _make_install(version_dir: Path, *, complete: bool) -> None:
    version_dir.mkdir(parents=True, exist_ok=True)
    (version_dir / ROBLOX_EXE).write_text("x")
    if not complete:
        return
    (version_dir / "AppSettings.xml").write_text("<Settings/>")
    for name in REQUIRED_INSTALL_DIRS:
        (version_dir / name).mkdir(parents=True, exist_ok=True)


class TestInstalledDetection(unittest.TestCase):
    def test_partial_install_not_listed_and_not_up_to_date(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "Roblox"
            new_name = "version-" + "a" * 32
            _make_install(root / "Versions" / new_name, complete=False)
            mgr = _mgr()
            mgr.roblox_roots = lambda: [root]  # type: ignore[method-assign]
            self.assertEqual(mgr.list_installed(), [])
            installed = mgr.detect_installed()
            self.assertFalse(installed["installed"])
            payload = _install_status_payload(
                installed, {"version": new_name, "checked_at": 1.0}, [], {}, "", False
            )
            self.assertFalse(payload["installed_up_to_date"])

    def test_complete_install_listed(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "Roblox"
            new_name = "version-" + "b" * 32
            _make_install(root / "Versions" / new_name, complete=True)
            mgr = _mgr()
            mgr.roblox_roots = lambda: [root]  # type: ignore[method-assign]
            versions = [item["version"] for item in mgr.list_installed()]
            self.assertEqual(versions, [new_name])

    def test_cleanup_partial_install_only_removes_new_folder(self):
        with TemporaryDirectory() as tmp:
            new_dir = Path(tmp) / "version-new"
            new_dir.mkdir()
            (new_dir / ROBLOX_EXE).write_text("x")
            mgr = _mgr()
            mgr._cleanup_partial_install(new_dir, existed=False)
            self.assertFalse(new_dir.exists())
            old_dir = Path(tmp) / "version-old"
            old_dir.mkdir()
            mgr._cleanup_partial_install(old_dir, existed=True)
            self.assertTrue(old_dir.exists())


class TestManagerSurface(unittest.TestCase):
    """Regression: every public entry must exist on the class.

    A mis-indented helper once swallowed the methods below it, so
    `status()` blew up at runtime while compileall stayed green.
    """

    def test_public_surface(self):
        for name in (
            "status",
            "detect_installed",
            "list_installed",
            "remove_old_versions",
            "roblox_roots",
            "find_install_blockers",
        ):
            self.assertTrue(callable(getattr(RobloxInstallManager, name, None)), name)

    def test_status_runs(self):
        self.assertTrue(_mgr().status()["ok"])


if __name__ == "__main__":
    unittest.main()
