"""Valet Bridge configuration handling (F5).

Responsibilities:
- Resolve MCP server commands relative to the install (exe) folder, so
  config.example.json can ship with plain names like ``vscode_mcp.exe`` or
  ``word_mcp.py`` instead of absolute personal paths.
- Make a missing config.json explicit instead of silently running with no
  servers: either copy it from config.example.json or report a clear error.

The module is import-safe without bridge.py, so the tray and the bridge can
both use it, and it is straightforward to unit test.
"""

import json
import shutil
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

# Command names that, when bare (no directory part), are looked up on PATH
# rather than relative to the install folder. Everything else that looks like a
# file is resolved next to the exe/workspace root.
PATH_COMMANDS = frozenset(
    {"python", "python3", "py", "node", "cmd", "powershell", "pwsh"}
)


def _is_absolute_like(path: str) -> bool:
    p = Path(path)
    if p.is_absolute():
        return True
    # Windows drive-relative or UNC paths Path does not always flag.
    return len(path) >= 2 and path[1] == ":" or path.startswith("\\\\")


def resolve_command(command: str, root: Path) -> str:
    """Resolve an MCP server command against the install folder.

    - Absolute paths are returned unchanged.
    - Bare interpreter names (python, node, py, ...) are left on PATH.
    - Any other relative path (``vscode_mcp.exe``, ``word_mcp.py``) is joined
      onto *root* so the exe runs its bundled servers from its own folder.
    """
    if not isinstance(command, str) or not command.strip():
        return command
    if _is_absolute_like(command):
        return command
    base = command.strip()
    if base.lower() in PATH_COMMANDS:
        return base
    if Path(base).parent == Path("."):
        # A bare filename that is not a known interpreter: resolve next to root.
        return str((root / base).resolve())
    # A relative path with directories: resolve against root too.
    return str((root / base).resolve())


def resolve_args(args: Any, root: Path) -> list:
    """Resolve relative file-like args (e.g. ``word_mcp.py``) against *root*.

    Flags (``-x``, ``--foo``) and absolute paths are left untouched; only args
    that look like a relative file path are joined onto root.
    """
    if not isinstance(args, list):
        return args
    resolved = []
    for arg in args:
        if not isinstance(arg, str) or not arg or arg.startswith("-"):
            resolved.append(arg)
            continue
        if _is_absolute_like(arg):
            resolved.append(arg)
            continue
        if any(sep in arg for sep in ("/", "\\")) or arg.lower().endswith(
            (".py", ".exe", ".js", ".mjs", ".cmd", ".bat")
        ):
            resolved.append(str((root / arg).resolve()))
        else:
            resolved.append(arg)
    return resolved


def resolve_server(server_config: Dict[str, Any], root: Path) -> Dict[str, Any]:
    """Return a copy of one server config with command/args resolved to *root*."""
    if not isinstance(server_config, dict):
        return server_config
    resolved = dict(server_config)
    if "command" in resolved:
        resolved["command"] = resolve_command(resolved.get("command"), root)
    if "args" in resolved:
        resolved["args"] = resolve_args(resolved.get("args"), root)
    return resolved


def resolve_servers(config: Dict[str, Any], root: Path) -> Dict[str, Any]:
    """Resolve every mcpServers entry; leaves other config keys untouched."""
    if not isinstance(config, dict):
        return config
    servers = config.get("mcpServers")
    if not isinstance(servers, dict):
        return config
    resolved = dict(config)
    resolved["mcpServers"] = {
        server_id: resolve_server(server_config, root)
        for server_id, server_config in servers.items()
    }
    return resolved


def ensure_config(
    config_path: Path, example_path: Path
) -> Tuple[bool, Optional[str]]:
    """Make sure *config_path* exists.

    Returns (ok, message):
    - (True, None): config already exists.
    - (True, "created ..."): config was copied from the example.
    - (False, "missing ..."): neither config nor example exists (tray must warn).
    """
    if config_path.exists():
        return True, None
    if not example_path.exists():
        return False, (
            f"{config_path.name} is missing and no {example_path.name} was found; "
            "MCP servers cannot start."
        )
    try:
        shutil.copyfile(example_path, config_path)
        return True, f"created {config_path.name} from {example_path.name}"
    except OSError as error:
        return False, f"could not create {config_path.name}: {error}"


def load_config_file(config_path: Path, root: Path) -> Dict[str, Any]:
    """Read and path-resolve config.json; raise a clear error if unreadable."""
    if not config_path.exists():
        raise FileNotFoundError(
            f"{config_path.name} not found next to the application ({root})."
        )
    try:
        raw = json.loads(config_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise RuntimeError(f"Could not read {config_path.name}: {error}") from error
    return resolve_servers(raw, root)
