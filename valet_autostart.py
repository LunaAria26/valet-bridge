"""Windows autostart via the HKCU Run key (no admin, no Task Scheduler).

Default is OFF. The toggle reads its state from the registry, never from an
environment variable, so an out-of-band change is reflected honestly. On
non-Windows (or a missing winreg) every helper degrades to a no-op / False, so
the module imports everywhere and the tray stays functional without autostart.
"""

import os
import sys
from typing import Optional

IS_WINDOWS = sys.platform == "win32"

RUN_KEY_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
DEFAULT_VALUE_NAME = "ValetBridge"


def _open_run_key(write: bool):
    import winreg

    access = winreg.KEY_SET_VALUE | winreg.KEY_QUERY_VALUE if write else winreg.KEY_QUERY_VALUE
    return winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY_PATH, 0, access)


def is_enabled(value_name: str = DEFAULT_VALUE_NAME) -> bool:
    """True only if the Run entry exists; never infer from any in-process flag."""
    if not IS_WINDOWS:
        return False
    import winreg

    try:
        with _open_run_key(write=False) as key:
            value, _kind = winreg.QueryValueEx(key, value_name)
            return bool(str(value).strip())
    except FileNotFoundError:
        return False
    except OSError:
        return False


def get_value(value_name: str = DEFAULT_VALUE_NAME) -> Optional[str]:
    """Return the raw command string stored in the Run entry, or None."""
    if not IS_WINDOWS:
        return None
    import winreg

    try:
        with _open_run_key(write=False) as key:
            value, _kind = winreg.QueryValueEx(key, value_name)
            return str(value)
    except (FileNotFoundError, OSError):
        return None


def _quote(path: str) -> str:
    # Windows Run values are run through the shell; quote the path so spaces in
    # the install location do not split the command.
    return f'"{path}"'


def enable(exe_path: str, value_name: str = DEFAULT_VALUE_NAME) -> bool:
    """Register *exe_path* to run at logon. Returns True on success."""
    if not IS_WINDOWS:
        return False
    if not exe_path or not os.path.isabs(exe_path):
        return False
    import winreg

    command = _quote(exe_path)
    try:
        with _open_run_key(write=True) as key:
            winreg.SetValueEx(key, value_name, 0, winreg.REG_SZ, command)
        return True
    except OSError:
        return False


def disable(value_name: str = DEFAULT_VALUE_NAME) -> bool:
    """Remove the Run entry. Returns True if it is gone afterwards."""
    if not IS_WINDOWS:
        return True
    import winreg

    try:
        with _open_run_key(write=True) as key:
            winreg.DeleteValue(key, value_name)
        return True
    except FileNotFoundError:
        return True  # already absent
    except OSError:
        return False


def toggle(exe_path: str, value_name: str = DEFAULT_VALUE_NAME) -> bool:
    """Flip autostart; return the new enabled state."""
    if is_enabled(value_name):
        disable(value_name)
        return False
    enable(exe_path, value_name)
    return is_enabled(value_name)


def current_executable() -> str:
    """The running exe path (frozen) or this script, so autostart points at us."""
    if getattr(sys, "frozen", False):
        return str(os.path.abspath(sys.executable))
    return str(os.path.abspath(sys.argv[0]))
