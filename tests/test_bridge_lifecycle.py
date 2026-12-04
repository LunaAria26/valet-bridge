import os
import subprocess
import sys
import unittest
from unittest.mock import MagicMock, patch

import bridge
import valet_lifecycle as life


class ChildSpawnHookTests(unittest.TestCase):
    def tearDown(self):
        bridge._child_spawn_hooks.clear()

    def test_hook_receives_spawned_pid(self):
        seen = []
        bridge.add_child_spawn_hook(seen.append)
        bridge._notify_child_spawn(4321)
        self.assertEqual(seen, [4321])

    def test_hook_is_deduplicated(self):
        seen = []
        bridge.add_child_spawn_hook(seen.append)
        bridge.add_child_spawn_hook(seen.append)
        self.assertEqual(len(bridge._child_spawn_hooks), 1)

    def test_raising_hook_does_not_break_spawn(self):
        def boom(_pid):
            raise RuntimeError("hook exploded")
        bridge.add_child_spawn_hook(boom)
        # Must not raise: a lifecycle failure never breaks the tool path.
        bridge._notify_child_spawn(1)


class MutexNameTests(unittest.TestCase):
    def test_same_root_same_name(self):
        a = life.default_mutex_name("C:/Work/App")
        b = life.default_mutex_name("C:/Work/App")
        self.assertEqual(a, b)
        self.assertTrue(a.startswith("Local\\ValetBridge-"))

    def test_different_root_different_name(self):
        a = life.default_mutex_name("C:/Work/App")
        b = life.default_mutex_name("C:/Work/Other")
        self.assertNotEqual(a, b)


class NonWindowsDegradeTests(unittest.TestCase):
    """On non-Windows every Windows-only helper is a safe no-op."""

    def test_mutex_acquires_without_windows(self):
        with patch.object(life, "IS_WINDOWS", False):
            m = life.SingleInstanceMutex("x")
            self.assertTrue(m.acquire())
            self.assertTrue(m.acquired)
            m.release()
            self.assertFalse(m.acquired)

    def test_job_create_is_success_noop(self):
        with patch.object(life, "IS_WINDOWS", False):
            self.assertTrue(life.JobObject().create())

    def test_job_assign_returns_false_offwindows(self):
        with patch.object(life, "IS_WINDOWS", False):
            self.assertFalse(life.JobObject().assign(1234))


class ChildRegistryTests(unittest.TestCase):
    def test_add_is_idempotent_and_removable(self):
        reg = life.ChildRegistry()
        reg.add(100)
        reg.add(100)
        reg.add(200)
        reg.add(-1)  # ignored
        self.assertEqual(sorted(reg.pids()), [100, 200])
        reg.remove(100)
        self.assertEqual(reg.pids(), [200])

    def test_terminate_all_kills_only_registered(self):
        reg = life.ChildRegistry()
        reg.add(11)
        reg.add(22)
        with patch.object(life, "terminate_tree") as kill:
            attempted = reg.terminate_all()
        self.assertEqual(sorted(attempted), [11, 22])
        self.assertEqual(kill.call_count, 2)
        self.assertEqual(reg.pids(), [])


class TerminateTreeTests(unittest.TestCase):
    def test_rejects_bad_pid(self):
        self.assertFalse(life.terminate_tree(0))
        self.assertFalse(life.terminate_tree(-5))
        self.assertFalse(life.terminate_tree("nope"))  # type: ignore[arg-type]

    def test_windows_uses_taskkill_by_pid(self):
        with patch.object(life, "IS_WINDOWS", True), patch.object(
            life.subprocess, "run"
        ) as run:
            ok = life.terminate_tree(4242)
        self.assertTrue(ok)
        args, _kwargs = run.call_args
        self.assertEqual(args[0], ["taskkill", "/PID", "4242", "/T", "/F"])

    def test_taskkill_failure_is_reported(self):
        with patch.object(life, "IS_WINDOWS", True), patch.object(
            life.subprocess, "run", side_effect=OSError("no taskkill")
        ):
            self.assertFalse(life.terminate_tree(4242))


class WindowsMutexMockTests(unittest.TestCase):
    """Exercise the Windows branch with mocked pywin32 modules."""

    def _fake_modules(self, already_exists: bool):
        win32api = MagicMock()
        win32api.GetLastError.return_value = life.ERROR_ALREADY_EXISTS if already_exists else 0
        win32event = MagicMock()
        win32event.CreateMutex.return_value = object()
        return {
            "win32api": win32api,
            "win32event": win32event,
            "pywintypes": MagicMock(),
        }

    def test_second_instance_detected(self):
        mods = self._fake_modules(already_exists=True)
        with patch.object(life, "IS_WINDOWS", True), patch.dict(sys.modules, mods):
            m = life.SingleInstanceMutex("Local\\ValetBridge-test")
            self.assertFalse(m.acquire())
            self.assertFalse(m.acquired)

    def test_first_instance_acquires(self):
        mods = self._fake_modules(already_exists=False)
        with patch.object(life, "IS_WINDOWS", True), patch.dict(sys.modules, mods):
            m = life.SingleInstanceMutex("Local\\ValetBridge-test")
            self.assertTrue(m.acquire())
            self.assertTrue(m.acquired)
            m.release()
            self.assertFalse(m.acquired)


if __name__ == "__main__":
    unittest.main()
