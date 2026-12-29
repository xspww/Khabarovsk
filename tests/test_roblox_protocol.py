"""Hermetic tests: Roblox URI protocols must stay on the official update path."""
import os
import sys
import types
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from services.roblox.roblox_install_manager import (
    REQUIRED_INSTALL_DIRS,
    ROBLOX_EXE,
    RobloxInstallManager,
    official_launcher_path,
)


class _FakeWinreg:
    HKEY_CURRENT_USER = 1
    HKEY_LOCAL_MACHINE = 2
    KEY_READ = 1
    KEY_WRITE = 2
    REG_SZ = 2

    def __init__(self):
        self.store = {}

    class _Key:
        def __init__(self, reg, hive, path):
            self.reg, self.hive, self.path = reg, hive, path

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    def CreateKey(self, hive, path):
        parts = str(path).split("\\")
        for index in range(1, len(parts) + 1):
            self.store.setdefault((hive, "\\".join(parts[:index])), {})
        return self._Key(self, hive, path)

    def SetValueEx(self, key, name, reserved, typ, value):
        self.store.setdefault((key.hive, key.path), {})[name] = value

    def OpenKey(self, hive, path, *args):
        if (hive, path) not in self.store:
            raise FileNotFoundError(path)
        return self._Key(self, hive, path)

    def QueryValueEx(self, key, name):
        return self.store[(key.hive, key.path)][name], self.REG_SZ

    def EnumKey(self, key, index):
        raise OSError("no children")

    def DeleteKey(self, hive, path):
        for key in list(self.store):
            if key[0] == hive and (key[1] == path or key[1].startswith(path + "\\")):
                self.store.pop(key, None)


class _FakeCtypes:
    class windll:
        class shell32:
            @staticmethod
            def SHChangeNotify(*args):
                return None


class TestRobloxProtocol(unittest.TestCase):
    def setUp(self):
        self.reg = _FakeWinreg()
        self._winreg = sys.modules.get("winreg")
        sys.modules["winreg"] = self.reg
        self._patch_name = patch("os.name", "nt")
        self._patch_name.start()
        self._patch_ctypes = patch(
            "services.roblox.roblox_install_manager.ctypes", _FakeCtypes
        )
        self._patch_ctypes.start()
        self.mgr = RobloxInstallManager.__new__(RobloxInstallManager)

    def tearDown(self):
        self._patch_ctypes.stop()
        self._patch_name.stop()
        if self._winreg is None:
            sys.modules.pop("winreg", None)
        else:
            sys.modules["winreg"] = self._winreg

    def _cmd(self, hive, scheme):
        return self.reg.store.get((hive, rf"Software\Classes\{scheme}\shell\open\command"), {}).get("")

    def test_register_points_to_official_launcher(self):
        with TemporaryDirectory() as tmp:
            launcher = Path(tmp) / "RobloxPlayerLauncher.exe"
            launcher.write_text("x", encoding="utf-8")
            cmd = f'"{launcher}" "%1"'
            for scheme in ("roblox", "roblox-player"):
                self.reg.CreateKey(self.reg.HKEY_LOCAL_MACHINE, rf"Software\Classes\{scheme}\shell\open\command")
                self.reg.SetValueEx(
                    self.reg._Key(self.reg, self.reg.HKEY_LOCAL_MACHINE, rf"Software\Classes\{scheme}\shell\open\command"),
                    "", 0, self.reg.REG_SZ, cmd,
                )
            beta = Path(tmp) / "Versions" / "version-aaa" / ROBLOX_EXE
            self.mgr.register_protocols(beta)
            for scheme in ("roblox", "roblox-player"):
                self.assertEqual(self._cmd(self.reg.HKEY_CURRENT_USER, scheme), cmd)
                self.assertTrue(self.mgr.protocol_points_to(beta, scheme))

    def test_upgrade_never_repins_beta(self):
        with TemporaryDirectory() as tmp:
            launcher = Path(tmp) / "RobloxPlayerLauncher.exe"
            launcher.write_text("x", encoding="utf-8")
            with patch("services.roblox.roblox_install_manager._roblox_roots", return_value=[Path(tmp)]):
                beta_a = Path(tmp) / "Versions" / "version-aaa" / ROBLOX_EXE
                beta_b = Path(tmp) / "Versions" / "version-bbb" / ROBLOX_EXE
                self.mgr.register_protocols(beta_a)
                first = self._cmd(self.reg.HKEY_CURRENT_USER, "roblox")
                self.mgr.register_protocols(beta_b)
                self.assertEqual(self._cmd(self.reg.HKEY_CURRENT_USER, "roblox"), first)
                self.assertNotIn("RobloxPlayerBeta.exe", first)

    def test_no_official_launcher_removes_hkcu_override(self):
        with TemporaryDirectory() as tmp:
            beta = Path(tmp) / "Versions" / "version-aaa" / ROBLOX_EXE
            pinned = f'"{beta}" "%1"'
            for scheme in ("roblox", "roblox-player"):
                key = rf"Software\Classes\{scheme}\shell\open\command"
                self.reg.CreateKey(self.reg.HKEY_CURRENT_USER, key)
                self.reg.SetValueEx(self.reg._Key(self.reg, self.reg.HKEY_CURRENT_USER, key), "", 0, self.reg.REG_SZ, pinned)
            with patch("services.roblox.roblox_install_manager._roblox_roots", return_value=[Path(tmp)]):
                self.assertIsNone(official_launcher_path())
                self.mgr.register_protocols(beta)
                self.assertIsNone(self._cmd(self.reg.HKEY_CURRENT_USER, "roblox"))
                self.assertTrue(self.mgr.protocol_points_to(beta, "roblox"))

    def test_pinned_beta_detected_as_hijack(self):
        with TemporaryDirectory() as tmp:
            launcher = Path(tmp) / "RobloxPlayerLauncher.exe"
            launcher.write_text("x", encoding="utf-8")
            beta = Path(tmp) / "Versions" / "version-aaa" / ROBLOX_EXE
            with patch("services.roblox.roblox_install_manager._roblox_roots", return_value=[Path(tmp)]):
                key = r"Software\Classes\roblox\shell\open\command"
                self.reg.CreateKey(self.reg.HKEY_CURRENT_USER, key)
                self.reg.SetValueEx(self.reg._Key(self.reg, self.reg.HKEY_CURRENT_USER, key), "", 0, self.reg.REG_SZ, f'"{beta}" "%1"')
                self.assertFalse(self.mgr.protocol_points_to(beta, "roblox"))
                self.mgr.register_protocols(beta)
                self.assertTrue(self.mgr.protocol_points_to(beta, "roblox"))

    def test_validate_install_accepts_untouched_protocol(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "Roblox" / "Versions" / "version-aaa"
            root.mkdir(parents=True)
            exe = root / ROBLOX_EXE
            exe.write_text("x", encoding="utf-8")
            (root / "AppSettings.xml").write_text("<Settings/>", encoding="utf-8")
            for name in REQUIRED_INSTALL_DIRS:
                (root / name).mkdir()
            self.assertEqual(self.mgr.validate_install(exe, require_protocol=True)["ok"], True)


if __name__ == "__main__":
    unittest.main()
