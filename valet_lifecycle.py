"""Windows lifecycle helpers for Valet Bridge: single instance, child job, tree kill.

Every helper degrades to a no-op when not on Windows or when pywin32 is missing,
so this module imports and the bridge runs unchanged on other platforms and in
tests. The Windows-only pywin32 imports happen inside methods, never at module
import time, so a non-Windows interpreter (or CI) never fails to import it.

Nothing here kills processes by image name: only PIDs the caller explicitly
hands over (the MCP children the bridge itself spawned) are terminated.
"""

import os
import subprocess
import sys
from typing import List, Optional

IS_WINDOWS = sys.platform == "win32"

# From winnt.h: JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE and
# JOBOBJECT_EXTENDED_LIMIT_INFORMATION (InfoType 9).
JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x2000
JOB_OBJECT_EXTENDED_LIMIT_INFORMATION = 9
# ERROR_ALREADY_EXISTS, returned by CreateMutex when the name already exists.
ERROR_ALREADY_EXISTS = 183


def default_mutex_name(workspace_root: str) -> str:
    """A mutex name that is unique per install (workspace) and per user session.

    Local\\ prefix keeps it in the per-session namespace, so two Windows users
    (or a service session) never collide, while a second launch of the same
    install in the same session does.
    """
    normalized = os.path.normcase(os.path.abspath(workspace_root))
    # FNV-1a 32-bit: stable, dependency-free, enough to avoid collisions here.
    h = 0x811C9DC5
    for byte in normalized.encode("utf-8", "replace"):
        h ^= byte
        h = (h * 0x01000193) & 0xFFFFFFFF
    return f"Local\\ValetBridge-{h:08x}"


class SingleInstanceMutex:
    """A named Windows mutex so at most one valet.exe runs per install/session."""

    def __init__(self, name: str) -> None:
        self.name = name
        self._handle: Optional[object] = None
        self._acquired = False

    def acquire(self) -> bool:
        """Return True if this call owns the mutex; False if another instance does."""
        if not IS_WINDOWS:
            # Non-Windows has no single-instance enforcement; report success so the
            # caller proceeds (real enforcement is a Windows tray concern).
            self._acquired = True
            return True
        if self._acquired:
            return True
        import win32api  # noqa: F401  (import kept local: Windows-only)
        import win32event
        import pywintypes

        try:
            self._handle = win32event.CreateMutex(None, False, self.name)
        except pywintypes.error:
            self._handle = None
            return False
        # GetLastError must be read immediately: CreateMutex succeeded, but 183
        # means the name already existed, i.e. another instance owns it.
        if win32api.GetLastError() == ERROR_ALREADY_EXISTS:
            self._close_handle()
            return False
        self._acquired = True
        return True

    def _close_handle(self) -> None:
        if self._handle is not None:
            try:
                import win32api

                win32api.CloseHandle(self._handle)
            except Exception:
                pass
            self._handle = None

    def release(self) -> None:
        self._close_handle()
        self._acquired = False

    @property
    def acquired(self) -> bool:
        return self._acquired


class JobObject:
    """A Windows Job Object whose children die when its handle closes.

    The tray creates one, keeps the handle for its lifetime, and assigns every
    MCP child the bridge spawns. If the tray is killed (even force-killed), the
    OS closes the handle and kills the children - no orphaned servers.
    """

    def __init__(self) -> None:
        self._job: Optional[object] = None
        self.pids: List[int] = []

    def create(self) -> bool:
        if not IS_WINDOWS:
            return True  # no-op success; nothing to enforce
        import win32job

        try:
            self._job = win32job.CreateJobObject(None, "")
            info = win32job.QueryInformationJobObject(
                self._job, JOB_OBJECT_EXTENDED_LIMIT_INFORMATION
            )
            info["BasicLimitInformation"]["LimitFlags"] |= (
                JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            )
            win32job.SetInformationJobObject(
                self._job, JOB_OBJECT_EXTENDED_LIMIT_INFORMATION, info
            )
            return True
        except Exception:
            self._job = None
            return False

    def assign(self, pid: int) -> bool:
        """Add a spawned child (by PID) to the job so it dies with the tray."""
        if not IS_WINDOWS or self._job is None:
            return False
        if not isinstance(pid, int) or pid <= 0:
            return False
        import win32api
        import win32con
        import win32job

        try:
            handle = win32api.OpenProcess(
                win32con.PROCESS_SET_QUOTA | win32con.PROCESS_TERMINATE,
                False,
                pid,
            )
        except Exception:
            return False
        try:
            win32job.AssignProcessToJobObject(self._job, handle)
            self.pids.append(pid)
            return True
        except Exception:
            return False
        finally:
            try:
                win32api.CloseHandle(handle)
            except Exception:
                pass

    def close(self) -> None:
        if self._job is not None:
            try:
                import win32api

                win32api.CloseHandle(self._job)
            except Exception:
                pass
            self._job = None


class ChildRegistry:
    """Tracks the PIDs this process started, for a bounded shutdown fallback.

    A clean quit stops the MCP servers through the bridge. If that stalls past
    the timeout, the tray force-kills only the PIDs registered here - never a
    process found by port or image name.
    """

    def __init__(self) -> None:
        self._pids: List[int] = []

    def add(self, pid: int) -> None:
        if isinstance(pid, int) and pid > 0 and pid not in self._pids:
            self._pids.append(pid)

    def remove(self, pid: int) -> None:
        if pid in self._pids:
            self._pids.remove(pid)

    def pids(self) -> List[int]:
        return list(self._pids)

    def terminate_all(self) -> List[int]:
        """Force-kill every registered PID tree; return the PIDs attempted."""
        attempted = list(self._pids)
        for pid in attempted:
            terminate_tree(pid)
        self._pids.clear()
        return attempted


def terminate_tree(pid: int) -> bool:
    """Force-kill one process and its descendants, by PID only.

    On Windows this uses ``taskkill /PID <pid> /T /F``; elsewhere SIGKILL. The
    caller must only pass PIDs it started itself (see ChildRegistry).
    """
    if not isinstance(pid, int) or pid <= 0:
        return False
    if IS_WINDOWS:
        try:
            subprocess.run(
                ["taskkill", "/PID", str(pid), "/T", "/F"],
                capture_output=True,
                timeout=10,
            )
            return True
        except Exception:
            return False
    try:
        os.kill(pid, 9)
        return True
    except Exception:
        return False
