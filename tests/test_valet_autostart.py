import sys
import unittest
from unittest.mock import MagicMock, patch

import valet_autostart as auto


class NonWindowsTests(unittest.TestCase):
    def test_all_noops_offwindows(self):
        with patch.object(auto, "IS_WINDOWS", False):
            self.assertFalse(auto.is_enabled())
            self.assertIsNone(auto.get_value())
            self.assertFalse(auto.enable("C:/x/valet.exe"))
            self.assertTrue(auto.disable())
            self.assertFalse(auto.toggle("C:/x/valet.exe"))


class RegistryMockTests(unittest.TestCase):
    """Exercise the Windows branch with a fake winreg; never touch the real hive."""

    def _fake_winreg(self, existing=None):
        winreg = MagicMock()
        winreg.HKEY_CURRENT_USER = object()
        winreg.KEY_SET_VALUE = 1
        winreg.KEY_QUERY_VALUE = 2
        winreg.REG_SZ = 1
        store = dict(existing or {})

        class _Key:
            def __enter__(self_inner):
                return object()
            def __exit__(self_inner, *a):
                return False

        def _open(*a, **k):
            return _Key()

        def _query(key, name):
            if name in store:
                return store[name], 1
            raise FileNotFoundError(name)

        def _set(key, name, _res, _kind, value):
            store[name] = value

        def _delete(key, name):
            if name not in store:
                raise FileNotFoundError(name)
            del store[name]

        winreg.OpenKey.side_effect = _open
        winreg.QueryValueEx.side_effect = _query
        winreg.SetValueEx.side_effect = _set
        winreg.DeleteValue.side_effect = _delete
        winreg._store = store
        return winreg

    def test_enable_writes_quoted_path(self):
        winreg = self._fake_winreg()
        with patch.object(auto, "IS_WINDOWS", True), patch.dict(sys.modules, {"winreg": winreg}):
            self.assertTrue(auto.enable("C:/Program Files/Valet/valet.exe"))
            self.assertEqual(winreg._store[auto.DEFAULT_VALUE_NAME], '"C:/Program Files/Valet/valet.exe"')
            self.assertTrue(auto.is_enabled())

    def test_enable_rejects_relative_path(self):
        winreg = self._fake_winreg()
        with patch.object(auto, "IS_WINDOWS", True), patch.dict(sys.modules, {"winreg": winreg}):
            self.assertFalse(auto.enable("valet.exe"))

    def test_disable_removes_and_is_idempotent(self):
        winreg = self._fake_winreg({auto.DEFAULT_VALUE_NAME: '"C:/x/valet.exe"'})
        with patch.object(auto, "IS_WINDOWS", True), patch.dict(sys.modules, {"winreg": winreg}):
            self.assertTrue(auto.disable())
            self.assertFalse(auto.is_enabled())
            self.assertTrue(auto.disable())  # already gone -> still True

    def test_toggle_flips(self):
        winreg = self._fake_winreg()
        with patch.object(auto, "IS_WINDOWS", True), patch.dict(sys.modules, {"winreg": winreg}):
            self.assertTrue(auto.toggle("C:/x/valet.exe"))
            self.assertTrue(auto.is_enabled())
            self.assertFalse(auto.toggle("C:/x/valet.exe"))
            self.assertFalse(auto.is_enabled())


if __name__ == "__main__":
    unittest.main()
