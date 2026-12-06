#!/usr/bin/env python3
import csv
import fnmatch
import json
import os
import re
import secrets
import shutil
import stat
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple
from urllib.error import URLError
from urllib.parse import unquote, urlparse
from urllib.request import urlopen

def _configure_stdio() -> None:
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8", errors="replace")


_configure_stdio()

IGNORED_DIRECTORIES = {
    ".git", ".hg", ".svn", ".venv", "venv", "node_modules",
    "__pycache__", ".pytest_cache", ".mypy_cache", ".next",
}
MAX_RESULTS = 500
MAX_FILE_CHARS = 200_000
MAX_READ_FILES_TOTAL_CHARS = 1_000_000
MAX_SEARCH_FILE_BYTES = 2 * 1024 * 1024
SAFE_PROJECT_SCRIPTS = {"build", "check", "format", "lint", "test", "typecheck"}
_ROOT_CACHE_TTL_SECONDS = 5
_ROOT_CACHE: Optional[Path] = None
_ROOT_CACHE_EXPIRES_AT = 0.0
_ROOT_DISCOVERY_ERROR: Optional[str] = None


def _vscode_active_folder() -> Optional[Path]:
    global _ROOT_CACHE, _ROOT_CACHE_EXPIRES_AT, _ROOT_DISCOVERY_ERROR

    env_error = None
    for env_name in ("ZS_WORKSPACE", "VSCODE_WORKSPACE"):
        env_dir = os.environ.get(env_name)
        if not env_dir:
            continue
        try:
            candidate = Path(env_dir).expanduser().resolve()
        except (OSError, RuntimeError, ValueError) as error:
            _warn_workspace_discovery(f"Ignoring invalid {env_name}: {error}")
            env_error = "env_invalid"
            continue
        if candidate.is_dir():
            _ROOT_CACHE = candidate
            _ROOT_CACHE_EXPIRES_AT = time.monotonic() + _ROOT_CACHE_TTL_SECONDS
            _ROOT_DISCOVERY_ERROR = None
            return candidate
        _warn_workspace_discovery(f"Ignoring {env_name}; not a directory: {candidate}")
        env_error = "env_invalid"

    now = time.monotonic()
    if _ROOT_CACHE is not None and now < _ROOT_CACHE_EXPIRES_AT:
        if _ROOT_CACHE.is_dir():
            _ROOT_DISCOVERY_ERROR = None
            return _ROOT_CACHE
        _ROOT_CACHE = None
        _ROOT_CACHE_EXPIRES_AT = 0.0

    for _ in range(2):
        candidate = _discover_vscode_active_folder()
        if candidate is not None:
            _ROOT_CACHE = candidate
            _ROOT_CACHE_EXPIRES_AT = time.monotonic() + _ROOT_CACHE_TTL_SECONDS
            _ROOT_DISCOVERY_ERROR = None
            return candidate
    if env_error and _ROOT_DISCOVERY_ERROR == "no_folder":
        _ROOT_DISCOVERY_ERROR = env_error
    return None


def _warn_workspace_discovery(message: str) -> None:
    try:
        sys.stderr.write(f"VS Code workspace discovery: {message}\n")
        sys.stderr.flush()
    except (OSError, ValueError):
        pass


def _discover_vscode_active_folder() -> Optional[Path]:
    global _ROOT_DISCOVERY_ERROR
    _ROOT_DISCOVERY_ERROR = "no_folder"
    if sys.platform == "win32":
        try:
            result = subprocess.run(
                ["tasklist", "/FO", "CSV", "/NH"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=5,
                check=False,
            )
            if result.returncode != 0:
                _ROOT_DISCOVERY_ERROR = "discovery_failed"
                _warn_workspace_discovery(
                    f"tasklist exited with status {result.returncode}"
                )
                return None
            process_names = {
                row[0].strip().casefold()
                for row in csv.reader(result.stdout.splitlines())
                if row
            }
            valid_procs = {"code.exe", "code - insiders.exe", "code - oss.exe", "vscodium.exe"}
            if not process_names.intersection(valid_procs):
                return None
        except (subprocess.SubprocessError, OSError, csv.Error) as error:
            _ROOT_DISCOVERY_ERROR = "discovery_failed"
            _warn_workspace_discovery(
                f"could not inspect running VS Code processes: {error}"
            )
            return None

    all_paths = list(_vscode_storage_paths())
    if sys.platform == "linux":
        config = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
        all_paths.append(config / "codium" / "User" / "globalStorage" / "storage.json")
        all_paths.append(config / "Code - OSS" / "User" / "globalStorage" / "storage.json")
        home = Path.home()
        all_paths.append(home / ".var/app/com.vscodium.codium/config/VSCodium/User/globalStorage/storage.json")
        all_paths.append(home / "snap/codium/current/.config/VSCodium/User/globalStorage/storage.json")

    unreadable_storage = False
    found_remote = False
    for storage_path in all_paths:
        if not storage_path.is_file():
            continue
        try:
            data = json.loads(storage_path.read_text(encoding="utf-8", errors="replace"))
        except (OSError, json.JSONDecodeError):
            unreadable_storage = True
            continue

        windows_state = data.get("windowsState") or {}
        uris = []
        last_folder = (windows_state.get("lastActiveWindow") or {}).get("folder")
        if last_folder:
            uris.append(last_folder)
        uris.extend(
            folder
            for window in (windows_state.get("openedWindows") or [])
            if (folder := (window or {}).get("folder"))
        )

        for uri in uris:
            try:
                parsed = urlparse(uri)
                if parsed.scheme and parsed.scheme.lower() not in ("file",):
                    if parsed.scheme.lower() in ("vscode-remote", "wsl", "ssh"):
                        found_remote = True
                    continue
                if parsed.scheme.lower() == "file":
                    path = unquote(parsed.path)
                    if parsed.netloc:
                        path = f"//{parsed.netloc}{path}"
                    if re.match(r"^/[A-Za-z]:/", path):
                        path = path[1:]
                else:
                    path = uri
                candidate = Path(path).expanduser().resolve()
            except (OSError, ValueError):
                continue
            if candidate.is_dir():
                _ROOT_DISCOVERY_ERROR = None
                return candidate
    if found_remote:
        _ROOT_DISCOVERY_ERROR = "remote_unsupported"
    elif unreadable_storage and _ROOT_DISCOVERY_ERROR == "no_folder":
        _ROOT_DISCOVERY_ERROR = "storage_unreadable"
    return None


def _vscode_storage_paths() -> List[Path]:
    if sys.platform == "win32":
        appdata = os.environ.get("APPDATA")
        paths = []
        if appdata:
            paths.extend(
                Path(appdata) / product / "User" / "globalStorage" / "storage.json"
                for product in ("Code", "Code - Insiders", "Code - OSS", "VSCodium")
            )
        portable = os.environ.get("VSCODE_PORTABLE")
        if portable:
            paths.append(
                Path(portable) / "user-data" / "User" / "globalStorage" / "storage.json"
            )
        return paths

    if sys.platform == "linux":
        config = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
        return [
            config / product / "User" / "globalStorage" / "storage.json"
            for product in ("Code", "Code - Insiders", "Code - OSS", "VSCodium")
        ]

    support = Path.home() / "Library" / "Application Support"
    return [
        support / product / "User" / "globalStorage" / "storage.json"
        for product in ("Code", "Code - Insiders", "Code - OSS", "VSCodium")
    ]


def get_root() -> Path:
    active = _vscode_active_folder()
    if active is None:
        raise RuntimeError("Open a project folder in VS Code before using the VS Code MCP server.")
    return active.resolve()


def normalize_target(
    rel_or_abs: str,
    root: Path,
    *,
    for_write: bool = False,
    follow_final_symlink: bool = True,
) -> Path:
    path = Path(rel_or_abs or ".")
    if not path.is_absolute():
        path = root / path
    if not follow_final_symlink and path.is_symlink():
        target = path.parent.resolve() / path.name
    else:
        target = path.resolve()
    try:
        relative = target.relative_to(root)
    except ValueError as error:
        raise ValueError(f"Path escapes workspace root: {rel_or_abs}") from error
    if for_write and any(part.casefold() == ".git" for part in relative.parts):
        raise ValueError(f"Refusing to modify protected Git metadata: {rel_or_abs}")
    return target


def _relative(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix() or "."


def _iter_files(base: Path) -> Iterable[Path]:
    if base.is_symlink():
        return
    if base.is_file():
        yield base
        return
    for current, dirs, names in os.walk(base):
        dirs[:] = sorted(
            name for name in dirs
            if name not in IGNORED_DIRECTORIES and not (Path(current) / name).is_symlink()
        )
        for name in sorted(names):
            candidate = Path(current) / name
            if not candidate.is_symlink():
                yield candidate


def _read_searchable_text(file_path: Path) -> Tuple[Optional[str], Optional[str]]:
    try:
        with file_path.open("rb") as file:
            data = file.read(MAX_SEARCH_FILE_BYTES + 1)
    except OSError:
        return None, "unreadable"
    if len(data) > MAX_SEARCH_FILE_BYTES:
        return None, "too_large"
    if b"\0" in data:
        return None, "binary"
    return data.decode("utf-8", errors="replace"), None


def _append_search_warning(
    results: List[Dict[str, Any]], skipped: Dict[str, int]
) -> None:
    if not any(skipped.values()):
        return
    details = ", ".join(
        f"{count} {label}"
        for label, count in (
            ("too large", skipped["too_large"]),
            ("binary", skipped["binary"]),
            ("unreadable", skipped["unreadable"]),
        )
        if count
    )
    if len(results) >= MAX_RESULTS:
        del results[MAX_RESULTS - 1:]
    results.append({"warning": f"Skipped files during search ({details})."})


def _terminate_process_tree(process: subprocess.Popen) -> None:
    if os.name == "nt":
        try:
            result = subprocess.run(
                ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=5,
                check=False,
            )
            if result.returncode == 0:
                return
            detail = result.stderr.strip() or f"taskkill exited with status {result.returncode}"
        except (OSError, subprocess.SubprocessError) as error:
            detail = f"{type(error).__name__}: {error}"
        try:
            sys.stderr.write(f"Could not terminate subprocess tree: {detail}\n")
        except (OSError, ValueError):
            pass
    try:
        process.kill()
    except OSError:
        pass


def _run_process(command: List[str], root: Path, timeout: int = 30) -> str:
    process = subprocess.Popen(
        command,
        cwd=str(root),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        shell=False,
    )
    try:
        stdout, stderr = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        _terminate_process_tree(process)
        try:
            process.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            try:
                process.kill()
            except OSError:
                pass
            process.communicate()
        raise
    output_parts = []
    if stdout.strip():
        output_parts.append(f"stdout:\n{stdout.strip()}")
    if stderr.strip():
        output_parts.append(f"stderr:\n{stderr.strip()}")
    output = "\n".join(output_parts) or "(no output)"
    if process.returncode:
        raise RuntimeError(
            f"Command exited with status {process.returncode}:\n{output[:MAX_FILE_CHARS]}"
        )
    return output[:MAX_FILE_CHARS]


def get_workspace_info() -> Dict[str, Any]:
    root = _vscode_active_folder()
    if root is None:
        return {
            "name": None,
            "path": None,
            "is_git_repository": False,
            "workspace_error": _ROOT_DISCOVERY_ERROR or "no_folder",
        }
    return {
        "name": root.name,
        "path": str(root),
        "is_git_repository": (root / ".git").exists(),
        "workspace_error": None,
    }


def get_project_info() -> Dict[str, Any]:
    root = get_root()
    info: Dict[str, Any] = {"workspace": root.name, "manifests": []}
    filenames = ("package.json", "pyproject.toml", "Cargo.toml", "go.mod", "pom.xml")
    candidates_by_name = {filename: [] for filename in filenames}
    solution_files = []
    for candidate in _iter_files(root):
        if candidate.name in candidates_by_name:
            candidates_by_name[candidate.name].append(candidate)
        elif candidate.suffix.lower() == ".sln":
            solution_files.append(candidate)

    for filename in filenames + ("*.sln",):
        candidates = (
            solution_files if filename == "*.sln"
            else candidates_by_name[filename]
        )
        for candidate in sorted(candidates, key=lambda item: _relative(item, root))[:10]:
            entry: Dict[str, Any] = {"path": _relative(candidate, root)}
            if candidate.name == "package.json":
                try:
                    package = json.loads(candidate.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError) as error:
                    entry["error"] = str(error)
                else:
                    entry["name"] = package.get("name")
                    entry["scripts"] = package.get("scripts", {})
            info["manifests"].append(entry)
    return info


def list_dir(path: str = ".") -> List[Dict[str, str]]:
    root = get_root()
    target = normalize_target(path, root)
    if not target.exists():
        raise FileNotFoundError(f"Directory not found: {path}")
    if not target.is_dir():
        raise NotADirectoryError(f"Not a directory: {path}")
    return [
        {
            "name": child.name,
            "path": _relative(child, root),
            "type": "directory" if child.is_dir() else "file",
        }
        for child in sorted(target.iterdir(), key=lambda item: (item.is_file(), item.name.lower()))
    ]


def list_tree(path: str = ".", max_depth: int = 3) -> List[Dict[str, Any]]:
    root = get_root()
    target = normalize_target(path, root)
    if not target.is_dir():
        raise NotADirectoryError(f"Not a directory: {path}")
    depth_limit = max(0, min(int(max_depth), 8))
    result: List[Dict[str, Any]] = []
    for current, dirs, files in os.walk(target):
        current_path = Path(current)
        depth = len(current_path.relative_to(target).parts)
        symlink_dirs = [
            name for name in dirs
            if name not in IGNORED_DIRECTORIES and (current_path / name).is_symlink()
        ]
        dirs[:] = sorted(
            name for name in dirs
            if name not in IGNORED_DIRECTORIES and name not in symlink_dirs
        )
        symlink_files = [
            name for name in files if (current_path / name).is_symlink()
        ]
        regular_files = [name for name in files if name not in symlink_files]
        for name in sorted(dirs) + sorted(regular_files) + sorted(symlink_dirs) + sorted(symlink_files):
            entry_path = current_path / name
            result.append({
                "path": _relative(entry_path, root),
                "type": (
                    "symlink" if entry_path.is_symlink()
                    else "directory" if entry_path.is_dir()
                    else "file"
                ),
            })
            if len(result) >= MAX_RESULTS:
                return result
        if depth >= depth_limit:
            dirs[:] = []
    return result


def find_files(path: str = ".", pattern: str = "*") -> List[str]:
    root = get_root()
    base = normalize_target(path, root)
    if not base.exists():
        raise FileNotFoundError(f"Path not found: {path}")
    if not base.is_dir():
        raise NotADirectoryError(f"Not a directory: {path}")
    matches = [
        _relative(file_path, root)
        for file_path in _iter_files(base)
        if fnmatch.fnmatch(file_path.name, pattern)
        or fnmatch.fnmatch(_relative(file_path, base), pattern)
    ]
    return matches[:MAX_RESULTS]


def search_files(path: str, query: str, file_pattern: str = "*", case_sensitive: bool = False) -> List[Dict[str, Any]]:
    root = get_root()
    target = normalize_target(path, root)
    if not target.exists():
        raise FileNotFoundError(f"Path not found: {path}")
    if not query.strip():
        raise ValueError("Search query cannot be empty.")
    needle = query if case_sensitive else query.lower()
    matches: List[Dict[str, Any]] = []
    skipped = {"too_large": 0, "binary": 0, "unreadable": 0}
    files = [target] if target.is_file() else _iter_files(target)
    for file_path in files:
        if not fnmatch.fnmatch(file_path.name, file_pattern):
            continue
        text, skip_reason = _read_searchable_text(file_path)
        if skip_reason:
            skipped[skip_reason] += 1
            continue
        if text is None:
            continue
        for line_number, line in enumerate(text.splitlines(), start=1):
            haystack = line if case_sensitive else line.lower()
            if needle in haystack:
                matches.append({
                    "path": _relative(file_path, root),
                    "line": line_number,
                    "text": line[:500],
                })
                if len(matches) >= MAX_RESULTS:
                    _append_search_warning(matches, skipped)
                    return matches
    _append_search_warning(matches, skipped)
    return matches


def find_references(
    path: str,
    symbol: str,
    file_pattern: str = "*",
    case_sensitive: bool = True,
    whole_word: bool = True,
) -> List[Dict[str, Any]]:
    root = get_root()
    target = normalize_target(path, root)
    if not target.exists():
        raise FileNotFoundError(f"Path not found: {path}")
    if not symbol.strip():
        raise ValueError("Symbol cannot be empty.")
    if len(symbol) > 256:
        raise ValueError("Symbol must be 256 characters or fewer.")

    needle = re.escape(symbol)
    if whole_word:
        needle = rf"(?<!\w){needle}(?!\w)"
    matcher = re.compile(needle, 0 if case_sensitive else re.IGNORECASE)
    matches: List[Dict[str, Any]] = []
    skipped = {"too_large": 0, "binary": 0, "unreadable": 0}
    files = [target] if target.is_file() else _iter_files(target)
    for file_path in files:
        if not fnmatch.fnmatch(file_path.name, file_pattern):
            continue
        text, skip_reason = _read_searchable_text(file_path)
        if skip_reason:
            skipped[skip_reason] += 1
            continue
        if text is None:
            continue
        for line_number, line in enumerate(text.splitlines(), start=1):
            for match in matcher.finditer(line):
                matches.append({
                    "path": _relative(file_path, root),
                    "line": line_number,
                    "column": match.start() + 1,
                    "match": match.group(0),
                    "text": line[:500],
                })
                if len(matches) >= MAX_RESULTS:
                    _append_search_warning(matches, skipped)
                    return matches
    _append_search_warning(matches, skipped)
    return matches


def get_bridge_health() -> Dict[str, Any]:
    bridge_port = int(os.environ.get("ZS_BRIDGE_PORT", "18613"))
    stream_port = int(os.environ.get("ZS_BRIDGE_STREAM_PORT", str(bridge_port + 1)))
    if not 1 <= stream_port <= 65535:
        raise ValueError("ZS_BRIDGE_STREAM_PORT must be between 1 and 65535.")

    url = f"http://127.0.0.1:{stream_port}/status"
    try:
        with urlopen(url, timeout=2) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (URLError, TimeoutError, OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise RuntimeError(f"Bridge health endpoint unavailable at {url}: {error}") from error
    if not isinstance(payload, dict):
        raise RuntimeError("Bridge health endpoint returned an invalid response.")
    version = payload.get("version")
    if not isinstance(version, str):
        raise RuntimeError("Bridge health response has an invalid version.")

    def nonnegative_int(field: str) -> int:
        value = payload.get(field)
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise RuntimeError(f"Bridge health response has an invalid {field} value.")
        return value

    busy = payload.get("busy")
    if not isinstance(busy, list):
        raise RuntimeError("Bridge health response has an invalid busy-call list.")
    last_call = payload.get("last_call")
    recent_error = payload.get("recent_error")
    if last_call is not None and not isinstance(last_call, dict):
        raise RuntimeError("Bridge health response has an invalid last-call summary.")
    if recent_error is not None and not isinstance(recent_error, dict):
        raise RuntimeError("Bridge health response has an invalid recent-error summary.")
    if last_call is not None:
        duration = last_call.get("duration_ms")
        if (
            not isinstance(last_call.get("ok"), bool)
            or isinstance(duration, bool)
            or not isinstance(duration, int)
            or duration < 0
        ):
            raise RuntimeError("Bridge health response has invalid last-call metrics.")
    if recent_error is not None and (
        not isinstance(recent_error.get("summary"), str)
        or not isinstance(recent_error.get("tool"), (str, type(None)))
    ):
        raise RuntimeError("Bridge health response has invalid recent-error metrics.")

    return {
        "reachable": True,
        "version": version,
        "active_clients": nonnegative_int("active_clients"),
        "progress_subscribers": nonnegative_int("subscribers"),
        "queued_calls": nonnegative_int("queue"),
        "busy_calls": len(busy),
        "last_call": last_call,
        "recent_error": recent_error,
    }


def _read_file_text(path: str) -> str:
    root = get_root()
    target = normalize_target(path, root)
    if not target.is_file():
        raise FileNotFoundError(f"File not found: {path}")
    return target.read_text(encoding="utf-8", errors="replace")


def read_file(path: str) -> str:
    content = _read_file_text(path)
    if len(content) > MAX_FILE_CHARS:
        return content[:MAX_FILE_CHARS] + "\n[truncated]"
    return content


def read_files(paths: List[str]) -> List[Dict[str, str]]:
    if len(paths) > 50:
        raise ValueError("Read at most 50 files per request.")
    results = []
    total_chars = 0
    for index, path in enumerate(paths):
        try:
            content = read_file(path)
        except (OSError, RuntimeError, ValueError) as error:
            results.append({"path": path, "error": str(error)})
            continue

        remaining = MAX_READ_FILES_TOTAL_CHARS - total_chars
        if len(content) > remaining:
            marker = "\n[truncated: combined output limit reached]"
            if remaining <= len(marker):
                results.append({
                    "path": path,
                    "error": "Combined output limit reached; this and later file contents were omitted.",
                })
            else:
                content = content[:remaining - len(marker)] + marker
                results.append({"path": path, "content": content})
            break
        results.append({"path": path, "content": content})
        total_chars += len(content)
    return results


def read_file_lines(path: str, start_line: int = 1, end_line: int = 200) -> str:
    if start_line < 1 or end_line < start_line:
        raise ValueError("Line numbers must be positive, and end_line must be >= start_line.")
    if end_line - start_line > 999:
        raise ValueError("Read at most 1000 lines per request.")
    root = get_root()
    target = normalize_target(path, root)
    if not target.is_file():
        raise FileNotFoundError(f"File not found: {path}")
    selected_lines = []
    with target.open("r", encoding="utf-8", errors="replace") as file:
        for number, line in enumerate(file, start=1):
            if number > end_line:
                break
            if number >= start_line:
                text = line[:-1] if line.endswith("\n") else line
                selected_lines.append(f"{number}: {text}")
    return "\n".join(selected_lines)


def get_file_info(path: str) -> Dict[str, Any]:
    root = get_root()
    target = normalize_target(path, root)
    if not target.exists():
        raise FileNotFoundError(f"Path not found: {path}")
    stat = target.stat()
    return {
        "path": _relative(target, root),
        "type": "directory" if target.is_dir() else "file",
        "size_bytes": stat.st_size,
        "modified": stat.st_mtime,
        "suffix": target.suffix,
    }


def get_file_outline(path: str) -> List[Dict[str, Any]]:
    content = _read_file_text(path)
    truncated = len(content) > MAX_FILE_CHARS
    content = content[:MAX_FILE_CHARS]
    patterns = (
        r"^\s*(?:async\s+)?def\s+([A-Za-z_]\w*)",
        r"^\s*class\s+([A-Za-z_]\w*)",
        r"^\s*(?:export\s+)?(?:async\s+)?function\s+([A-Za-z_$][\w$]*)",
        r"^\s*(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?(?:function|\([^)]*\)\s*=>|[A-Za-z_$][\w$]*\s*=>)",
    )
    result = []
    for line_number, line in enumerate(content.splitlines(), start=1):
        for pattern in patterns:
            match = re.search(pattern, line)
            if match:
                result.append({"name": match.group(1), "line": line_number})
                break
    if truncated:
        result = result[:MAX_RESULTS - 1]
        result.append({
            "warning": f"Outline truncated at {MAX_FILE_CHARS} characters; later declarations are omitted."
        })
    else:
        result = result[:MAX_RESULTS]
    return result


def create_file(path: str, content: str = "") -> str:
    root = get_root()
    target = normalize_target(path, root, for_write=True)
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        with target.open("x", encoding="utf-8", newline="") as file:
            file.write(content)
    except FileExistsError as error:
        raise FileExistsError(f"File already exists: {path}") from error
    return f"Created {_relative(target, root)}"


def _read_text_for_edit(target: Path) -> str:
    try:
        with target.open("r", encoding="utf-8", newline="") as file:
            return file.read()
    except UnicodeDecodeError as error:
        raise ValueError(f"File is not valid UTF-8; refusing to modify it: {target}") from error


def _edit_mismatch_hint(content: str, old_text: str) -> str:
    if len(content) > 1_000_000 or len(old_text) > 100_000:
        return " Matching is exact; check whitespace, LF/CRLF line endings, and the current file contents."
    normalized_content = content.replace("\r\n", "\n").replace("\r", "\n")
    normalized_old = old_text.replace("\r\n", "\n").replace("\r", "\n")
    if normalized_old in normalized_content:
        return " A LF/CRLF line-ending mismatch may be the cause."
    compact_content = re.sub(r"\s+", "", normalized_content)
    compact_old = re.sub(r"\s+", "", normalized_old)
    if compact_old and compact_old in compact_content:
        return " A whitespace mismatch (spaces, tabs, or indentation) may be the cause."
    return " Matching is exact; check whitespace, LF/CRLF line endings, and the current file contents."


def _write_text_atomically(target: Path, content: str) -> None:
    try:
        target_mode = stat.S_IMODE(target.stat().st_mode)
    except FileNotFoundError:
        target_mode = None

    temporary = None
    try:
        for _ in range(100):
            candidate = target.with_name(f".{target.name}.{secrets.token_hex(8)}.tmp")
            try:
                output = candidate.open("x", encoding="utf-8", newline="")
            except FileExistsError:
                continue
            temporary = candidate
            break
        if temporary is None:
            raise FileExistsError(f"Could not create a temporary file beside {target}")

        with output:
            output.write(content)
        if target_mode is not None:
            os.chmod(temporary, target_mode)
        os.replace(temporary, target)
    finally:
        if temporary is not None:
            try:
                temporary.unlink()
            except FileNotFoundError:
                pass


def write_file(path: str, content: str) -> str:
    root = get_root()
    target = normalize_target(path, root, for_write=True)
    target.parent.mkdir(parents=True, exist_ok=True)
    _write_text_atomically(target, content)
    return f"Saved {_relative(target, root)}"


def edit_file(path: str, old_text: str, new_text: str, replace_all: bool = False) -> str:
    if not old_text:
        raise ValueError("old_text cannot be empty.")
    root = get_root()
    target = normalize_target(path, root, for_write=True)
    if not target.is_file():
        raise FileNotFoundError(f"File not found: {path}")
    content = _read_text_for_edit(target)
    occurrences = content.count(old_text)
    if occurrences == 0:
        raise ValueError(f"The exact old_text was not found.{_edit_mismatch_hint(content, old_text)}")
    if not replace_all and occurrences != 1:
        raise ValueError(f"old_text occurs {occurrences} times; provide a unique snippet or set replace_all.")
    updated = content.replace(old_text, new_text) if replace_all else content.replace(old_text, new_text, 1)
    _write_text_atomically(target, updated)
    return f"Updated {_relative(target, root)} ({occurrences if replace_all else 1} replacement(s))"


def create_directory(path: str) -> str:
    root = get_root()
    target = normalize_target(path, root, for_write=True)
    target.mkdir(parents=True, exist_ok=True)
    return f"Directory ready: {_relative(target, root)}"


def move_file(source: str, destination: str) -> str:
    root = get_root()
    source_path = normalize_target(
        source, root, for_write=True, follow_final_symlink=False
    )
    destination_path = normalize_target(destination, root, for_write=True)
    destination_name = Path(destination).name
    case_only_rename = (
        os.name == "nt"
        and source_path.parent == destination_path.parent
        and source_path.name.casefold() == destination_name.casefold()
        and source_path.name != destination_name
    )
    if case_only_rename:
        destination_path = source_path.with_name(destination_name)
    if not source_path.is_symlink() and not source_path.is_file():
        raise FileNotFoundError(f"File not found: {source}")
    if (destination_path.exists() or destination_path.is_symlink()) and not case_only_rename:
        raise FileExistsError(f"Destination already exists: {destination}")
    destination_path.parent.mkdir(parents=True, exist_ok=True)
    if case_only_rename:
        for _ in range(100):
            intermediate = source_path.with_name(
                f".{source_path.name}.{secrets.token_hex(8)}.rename"
            )
            if not intermediate.exists() and not intermediate.is_symlink():
                break
        else:
            raise FileExistsError(f"Could not create an intermediate path for: {source}")
        source_path.rename(intermediate)
        try:
            intermediate.rename(destination_path)
        except OSError:
            intermediate.rename(source_path)
            raise
    else:
        source_path.rename(destination_path)
    return f"Moved {_relative(source_path, root)} to {_relative(destination_path, root)}"


def copy_file(source: str, destination: str) -> str:
    root = get_root()
    source_path = normalize_target(source, root)
    destination_path = normalize_target(destination, root, for_write=True)
    if not source_path.is_file():
        raise FileNotFoundError(f"File not found: {source}")
    if destination_path.exists():
        raise FileExistsError(f"Destination already exists: {destination}")
    destination_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source_path, destination_path)
    return f"Copied {_relative(source_path, root)} to {_relative(destination_path, root)}"


def git_status() -> str:
    root = get_root()
    return _run_process(["git", "status", "--short", "--branch"], root)


def git_diff(path: str = "") -> str:
    root = get_root()
    command = ["git", "diff", "--"]
    if path:
        command.append(_relative(normalize_target(path, root), root))
    return _run_process(command, root)


def git_log(limit: int = 10) -> str:
    if limit < 1 or limit > 50:
        raise ValueError("limit must be between 1 and 50.")
    return _run_process(["git", "log", f"-{limit}", "--oneline", "--decorate"], get_root())


def git_branches() -> str:
    return _run_process(
        ["git", "branch", "--format=%(refname:short)"],
        get_root(),
    )


def delete_file(path: str) -> str:
    root = get_root()
    target = normalize_target(
        path, root, for_write=True, follow_final_symlink=False
    )
    if target == root or any(
        part.casefold() == ".git" for part in target.relative_to(root).parts
    ):
        raise ValueError(f"Refusing to delete protected path: {path}")
    if target.is_dir():
        raise IsADirectoryError(f"Not a file (directories are not deleted): {path}")
    if not target.is_file():
        raise FileNotFoundError(f"File not found: {path}")
    target.unlink()
    return f"Deleted {_relative(target, root)}"


def apply_patch(path: str, edits: List[Dict[str, Any]]) -> str:
    """Apply exact replacements in order; each edit matches the prior edit's result."""
    if not isinstance(edits, list) or not edits:
        raise ValueError("edits must be a non-empty list.")
    root = get_root()
    target = normalize_target(path, root, for_write=True)
    if not target.is_file():
        raise FileNotFoundError(f"File not found: {path}")
    content = _read_text_for_edit(target)
    for index, edit in enumerate(edits, start=1):
        if not isinstance(edit, dict):
            raise ValueError(f"Edit {index} must be an object with old_text and new_text.")
        old_text = edit.get("old_text")
        new_text = edit.get("new_text")
        if not isinstance(old_text, str) or not old_text or not isinstance(new_text, str):
            raise ValueError(f"Edit {index} needs a non-empty old_text and a string new_text.")
        occurrences = content.count(old_text)
        if occurrences != 1:
            raise ValueError(f"Edit {index}: old_text occurs {occurrences} times; it must match exactly once. No changes were written.")
        content = content.replace(old_text, new_text, 1)
    _write_text_atomically(target, content)
    return f"Patched {_relative(target, root)} ({len(edits)} edit(s))"


def git_add(paths: List[str]) -> str:
    if not isinstance(paths, list) or not paths:
        raise ValueError("paths must be a non-empty list.")
    root = get_root()
    relatives = [_relative(normalize_target(item, root), root) for item in paths]
    if "." in relatives:
        raise ValueError("Stage specific paths, not the whole workspace.")
    _run_process(["git", "add", "--", *relatives], root)
    return f"Staged {len(relatives)} path(s): " + ", ".join(relatives)


def git_commit(message: str) -> str:
    if not isinstance(message, str) or not message.strip():
        raise ValueError("Commit message cannot be empty.")
    return _run_process(["git", "commit", "-m", message.strip()], get_root(), timeout=120)


def run_command(command: str, args: Optional[List[str]] = None) -> str:
    if not command.strip():
        raise ValueError("Command cannot be empty.")
    root = get_root()
    extra_args = args or []
    if os.name == "nt":
        return _run_process(["cmd.exe", "/c", command, *extra_args], root, timeout=30)
    return _run_process([command, *extra_args], root, timeout=30)


def _package_script_command(script: str, root: Path) -> List[str]:
    if script not in SAFE_PROJECT_SCRIPTS:
        raise ValueError(f"Script must be one of: {', '.join(sorted(SAFE_PROJECT_SCRIPTS))}.")
    package_path = root / "package.json"
    if not package_path.is_file():
        raise FileNotFoundError("No package.json found in the workspace root.")
    try:
        package = json.loads(package_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise RuntimeError(f"Could not read package.json: {error}") from error
    if script not in (package.get("scripts") or {}):
        raise ValueError(f"package.json does not define the '{script}' script.")
    manager = "npm"
    if (root / "pnpm-lock.yaml").exists():
        manager = "pnpm"
    elif (root / "yarn.lock").exists():
        manager = "yarn"
    elif (root / "bun.lock").exists() or (root / "bun.lockb").exists():
        manager = "bun"
    if os.name == "nt":
        return ["cmd.exe", "/c", manager, "run", script]
    return [manager, "run", script]


def run_project_script(script: str) -> str:
    root = get_root()
    return _run_process(_package_script_command(script, root), root, timeout=300)


def run_tests() -> str:
    root = get_root()
    package_path = root / "package.json"
    if package_path.is_file():
        try:
            package = json.loads(package_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise RuntimeError(f"Could not read package.json: {error}") from error
        if not isinstance(package, dict):
            raise RuntimeError("package.json must contain a JSON object.")
        scripts = package.get("scripts", {})
        if scripts is not None and not isinstance(scripts, dict):
            raise RuntimeError("package.json scripts must be an object.")
        if isinstance(scripts, dict) and "test" in scripts:
            return run_project_script("test")
    if (root / "pyproject.toml").is_file() or (root / "pytest.ini").is_file():
        return _run_process([sys.executable, "-m", "pytest"], root, timeout=300)
    if any(root.glob("*.sln")) or any(root.glob("*.csproj")):
        return _run_process(["dotnet", "test"], root, timeout=300)
    raise FileNotFoundError("No supported test setup found (package.json, pytest, or .NET project).")


def _property(name: str, schema: Dict[str, Any]) -> Dict[str, Any]:
    return {"name": name, **schema}


def _tool(name: str, description: str, properties: Dict[str, Any], required: Optional[List[str]] = None) -> Dict[str, Any]:
    return {
        "name": name,
        "description": description,
        "inputSchema": {
            "type": "object",
            "properties": properties,
            "required": required or [],
        },
    }


STR = {"type": "string"}
TOOLS = [
    _tool("get_workspace_info", "Get the active VS Code workspace name, path, and whether it is a Git repository.", {}),
    _tool("get_project_info", "Inspect common project manifests throughout the workspace and package scripts.", {}),
    _tool("list_dir", "List files and folders in the workspace.", {"path": STR}),
    _tool("list_tree", "List a bounded workspace tree; symlinks are labeled but not traversed, and build/dist are included.", {"path": STR, "max_depth": {"type": "integer", "minimum": 0, "maximum": 8}}),
    _tool("find_files", "Find workspace files by glob pattern.", {"path": STR, "pattern": STR}),
    _tool("search_files", "Search workspace text files; binary, unreadable, and files over 2 MiB are skipped and summarized in a warning result.", {"path": STR, "query": STR, "file_pattern": STR, "case_sensitive": {"type": "boolean"}}, ["path", "query"]),
    _tool("find_references", "Find literal references; binary, unreadable, and files over 2 MiB are skipped and summarized in a warning result.", {"path": STR, "symbol": STR, "file_pattern": STR, "case_sensitive": {"type": "boolean"}, "whole_word": {"type": "boolean"}}, ["path", "symbol"]),
    _tool("get_bridge_health", "Get read-only local bridge connection, call latency, and recent error status.", {}),
    _tool("read_file", "Read a UTF-8 text file in the workspace.", {"path": STR}, ["path"]),
    _tool("read_files", "Read up to 50 workspace files with per-file errors and a 1,000,000-character combined content limit.", {"paths": {"type": "array", "items": STR}}, ["paths"]),
    _tool("read_file_lines", "Read up to 1000 inclusive lines from a UTF-8 workspace file.", {"path": STR, "start_line": {"type": "integer", "minimum": 1}, "end_line": {"type": "integer", "minimum": 1}}, ["path"]),
    _tool("get_file_info", "Get size, type, extension, and modification time for a workspace path.", {"path": STR}, ["path"]),
    _tool("get_file_outline", "List class and function declarations from a source file.", {"path": STR}, ["path"]),
    _tool("create_file", "Create a new file without overwriting an existing file.", {"path": STR, "content": STR}, ["path"]),
    _tool("write_file", "Write or replace a UTF-8 text file inside the workspace.", {"path": STR, "content": STR}, ["path", "content"]),
    _tool("edit_file", "Replace an exact text snippet; by default the snippet must be unique.", {"path": STR, "old_text": STR, "new_text": STR, "replace_all": {"type": "boolean"}}, ["path", "old_text", "new_text"]),
    _tool("create_directory", "Create a directory inside the workspace.", {"path": STR}, ["path"]),
    _tool("move_file", "Move a file inside the workspace without overwriting a destination.", {"source": STR, "destination": STR}, ["source", "destination"]),
    _tool("copy_file", "Copy a file inside the workspace without overwriting a destination.", {"source": STR, "destination": STR}, ["source", "destination"]),
    _tool("git_status", "Show the current Git branch and working-tree status.", {}),
    _tool("git_diff", "Show unstaged Git changes, optionally for one workspace path.", {"path": STR}),
    _tool("git_log", "Show recent Git commits.", {"limit": {"type": "integer", "minimum": 1, "maximum": 50}}),
    _tool("git_branches", "List local Git branches.", {}),
    _tool("run_command", "Run an unrestricted command with the workspace as its working directory. On Windows this uses cmd.exe /c and interprets shell syntax; only use trusted commands.", {"command": STR, "args": {"type": "array", "items": STR}}, ["command"]),
    _tool("run_project_script", "Run a named package.json script (build, check, format, lint, test, typecheck). The script contents are project-defined and may execute arbitrary code.", {"script": STR}, ["script"]),
    _tool("run_tests", "Run a configured package.json test script, or fall back to pytest or .NET tests.", {}),
    _tool("delete_file", "Delete one file inside the workspace; directories, the workspace root, and .git are refused.", {"path": STR}, ["path"]),
    _tool("apply_patch", "Apply exact text replacements in order; each old_text must occur once in the result of prior edits. The file is unchanged if any edit fails.", {"path": STR, "edits": {"type": "array", "items": {"type": "object", "properties": {"old_text": STR, "new_text": STR}, "required": ["old_text", "new_text"]}}}, ["path", "edits"]),
    _tool("git_add", "Stage specific workspace paths; staging the whole workspace is refused.", {"paths": {"type": "array", "items": STR}}, ["paths"]),
    _tool("git_commit", "Commit the currently staged changes with a message; no auto-staging and no amend.", {"message": STR}, ["message"]),
]


def _validate_parameter(name: str, value: Any, schema: Dict[str, Any]) -> None:
    expected_type = schema.get("type")
    valid = {
        "array": isinstance(value, list),
        "boolean": type(value) is bool,
        "integer": type(value) is int,
        "number": type(value) in (int, float),
        "object": isinstance(value, dict),
        "string": isinstance(value, str),
    }.get(expected_type, True)
    if not valid:
        raise ValueError(f"Parameter '{name}' must be {expected_type}.")

    if expected_type in ("integer", "number"):
        if "minimum" in schema and value < schema["minimum"]:
            raise ValueError(f"Parameter '{name}' must be at least {schema['minimum']}.")
        if "maximum" in schema and value > schema["maximum"]:
            raise ValueError(f"Parameter '{name}' must be at most {schema['maximum']}.")

    if expected_type == "array":
        item_schema = schema.get("items")
        if isinstance(item_schema, dict):
            for index, item in enumerate(value):
                _validate_parameter(f"{name}[{index}]", item, item_schema)
    elif expected_type == "object":
        properties = schema.get("properties", {})
        missing = [key for key in schema.get("required", []) if key not in value]
        if missing:
            raise ValueError(
                f"Parameter '{name}' is missing required field(s): {', '.join(missing)}."
            )
        for key, item in value.items():
            item_schema = properties.get(key)
            if isinstance(item_schema, dict):
                _validate_parameter(f"{name}.{key}", item, item_schema)


def tool_dispatch(name: str, args: Dict[str, Any]) -> Any:
    if not isinstance(name, str):
        raise ValueError("Tool name must be a string.")
    if not isinstance(args, dict):
        raise ValueError("Tool arguments must be an object.")
    tool = next((entry for entry in TOOLS if entry["name"] == name), None)
    if tool is None:
        raise ValueError(f"Unknown tool: {name}")
    input_schema = tool["inputSchema"]
    missing = [key for key in input_schema.get("required", []) if key not in args]
    if missing:
        raise ValueError(f"Missing required parameter(s): {', '.join(missing)}.")
    for key, value in args.items():
        schema = input_schema.get("properties", {}).get(key)
        if isinstance(schema, dict):
            _validate_parameter(key, value, schema)

    handlers = {
        "get_workspace_info": lambda: get_workspace_info(),
        "get_project_info": lambda: get_project_info(),
        "list_dir": lambda: list_dir(args.get("path", ".")),
        "list_tree": lambda: list_tree(args.get("path", "."), args.get("max_depth", 3)),
        "find_files": lambda: find_files(args.get("path", "."), args.get("pattern", "*")),
        "search_files": lambda: search_files(args["path"], args["query"], args.get("file_pattern", "*"), args.get("case_sensitive", False)),
        "find_references": lambda: find_references(
            args.get("path", "."),
            args["symbol"],
            args.get("file_pattern", "*"),
            args.get("case_sensitive", True),
            args.get("whole_word", True),
        ),
        "get_bridge_health": lambda: get_bridge_health(),
        "read_file": lambda: read_file(args["path"]),
        "read_files": lambda: read_files(args["paths"]),
        "read_file_lines": lambda: read_file_lines(args["path"], args.get("start_line", 1), args.get("end_line", 200)),
        "get_file_info": lambda: get_file_info(args["path"]),
        "get_file_outline": lambda: get_file_outline(args["path"]),
        "create_file": lambda: create_file(args["path"], args.get("content", "")),
        "write_file": lambda: write_file(args["path"], args["content"]),
        "edit_file": lambda: edit_file(args["path"], args["old_text"], args["new_text"], args.get("replace_all", False)),
        "create_directory": lambda: create_directory(args["path"]),
        "move_file": lambda: move_file(args["source"], args["destination"]),
        "copy_file": lambda: copy_file(args["source"], args["destination"]),
        "git_status": lambda: git_status(),
        "git_diff": lambda: git_diff(args.get("path", "")),
        "git_log": lambda: git_log(args.get("limit", 10)),
        "git_branches": lambda: git_branches(),
        "run_command": lambda: run_command(args["command"], args.get("args", [])),
        "run_project_script": lambda: run_project_script(args["script"]),
        "run_tests": lambda: run_tests(),
        "delete_file": lambda: delete_file(args["path"]),
        "apply_patch": lambda: apply_patch(args["path"], args["edits"]),
        "git_add": lambda: git_add(args["paths"]),
        "git_commit": lambda: git_commit(args["message"]),
    }
    return handlers[name]()


def send_message(message: Dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(message, separators=(",", ":"), ensure_ascii=False) + "\n")
    sys.stdout.flush()


def handle_request(request: Dict[str, Any]) -> None:
    method = request.get("method")
    request_id = request.get("id")
    params = request.get("params", {})

    if method in ("initialize", "ping"):
        result = {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": "vscode-mcp", "version": "2.0.0"},
        } if method == "initialize" else {}
        send_message({"jsonrpc": "2.0", "id": request_id, "result": result})
        return

    if (
        isinstance(method, str)
        and method.startswith("notifications/")
        and request_id is None
    ):
        return

    if method == "tools/list":
        if _vscode_active_folder() is None:
            _warn_workspace_discovery(
                "No active workspace detected; listing tools so get_workspace_info can report the reason."
            )
        send_message({"jsonrpc": "2.0", "id": request_id, "result": {"tools": TOOLS}})
        return

    if method == "tools/call":
        if not isinstance(params, dict):
            send_message({
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {"code": -32602, "message": "Invalid params: expected an object."},
            })
            return
        try:
            output = tool_dispatch(params.get("name", ""), params.get("arguments", {}))
            text = output if isinstance(output, str) else json.dumps(output, ensure_ascii=False)
            send_message({
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "content": [{"type": "text", "text": text}],
                    "structuredContent": {"result": output},
                },
            })
        except Exception as error:
            send_message({
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {"code": -32603, "message": str(error)},
            })
        return

    send_message({
        "jsonrpc": "2.0",
        "id": request_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    })


def serve_stdio() -> None:
    for line in sys.stdin:
        stripped = line.strip()
        if not stripped:
            continue
        try:
            request = json.loads(stripped)
        except json.JSONDecodeError:
            continue
        if not isinstance(request, dict):
            continue
        try:
            handle_request(request)
        except Exception as error:
            try:
                sys.stderr.write(f"MCP request failed: {type(error).__name__}: {error}\n")
                sys.stderr.flush()
            except (OSError, ValueError):
                pass
            if request.get("id") is not None:
                try:
                    send_message({
                        "jsonrpc": "2.0",
                        "id": request["id"],
                        "error": {"code": -32603, "message": str(error)},
                    })
                except (BrokenPipeError, OSError, ValueError) as send_error:
                    try:
                        sys.stderr.write(
                            f"MCP error response failed: {type(send_error).__name__}: {send_error}\n"
                        )
                        sys.stderr.flush()
                    except (OSError, ValueError):
                        pass
                    break


if __name__ == "__main__":
    serve_stdio()
