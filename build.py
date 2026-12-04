#!/usr/bin/env python3
"""Build Valet Bridge for Windows (F8).

Creates an isolated virtualenv, installs requirements-build.txt, and runs
PyInstaller in ONEDIR / --noconsole mode. Everything is written under
tmp/f8-build (ignored by Git). The production bridge.exe and vscode_mcp.exe in
the repo root are never touched.

Usage:
  python build.py              build, then write SHA-256 sums and scan
  python build.py --scan-only  sums and scan of an existing build

The forbidden-string scan checks (1) every file in the build output, as ASCII
and UTF-16LE, case-insensitive, and (2) the project sources that get compiled
into the bundle. Step 2 is needed because PyInstaller keeps compiled modules
zlib-compressed inside the exe, so step 1 alone cannot see their strings.
"""

import argparse
import hashlib
import shutil
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
APP_NAME = "valet"
ENTRY = "tray_app.py"
BUILD_ROOT = ROOT / "tmp" / "f8-build"
VENV_DIR = BUILD_ROOT / ".venv"
DIST_DIR = BUILD_ROOT / "dist"
WORK_DIR = BUILD_ROOT / "work"
SPEC_DIR = BUILD_ROOT / "spec"
OUT_DIR = DIST_DIR / APP_NAME
SUMS_PATH = BUILD_ROOT / "SHA256SUMS.txt"

# Files the bundle needs next to valet.exe: the Word MCP server runs as
# "python word_mcp.py" (see config.example.json) and the tray seeds config.json
# from the example.
SIDECAR_FILES = ("config.example.json", "vscode_mcp.exe", "word_mcp.py", "word_presets.py")
BUNDLED_SOURCES = (
    "tray_app.py",
    "bridge.py",
    "valet_autostart.py",
    "valet_config.py",
    "valet_lifecycle.py",
    "word_mcp.py",
    "word_presets.py",
    "config.example.json",
)
HIDDEN_IMPORTS = (
    "pystray._win32",
    "win32event",
    "win32job",
    "win32api",
    "winerror",
)
FORBIDDEN = ("snapgent",)


def _inside_build_root(path: Path) -> Path:
    resolved = path.resolve()
    resolved.relative_to(BUILD_ROOT.resolve())  # raises ValueError if outside
    return resolved


def run(cmd) -> None:
    text = [str(part) for part in cmd]
    print("+ " + " ".join(text), flush=True)
    result = subprocess.run(text, cwd=str(ROOT))
    if result.returncode != 0:
        print(f"FAILED (exit {result.returncode}): {' '.join(text)}", file=sys.stderr)
        raise SystemExit(result.returncode)


def venv_python() -> Path:
    sub = "Scripts/python.exe" if sys.platform == "win32" else "bin/python"
    return VENV_DIR / sub


def ensure_venv() -> str:
    if not venv_python().exists():
        print(f"creating isolated venv: {VENV_DIR}", flush=True)
        venv.EnvBuilder(with_pip=True).create(str(_inside_build_root(VENV_DIR)))
    python = str(venv_python())
    run([python, "-m", "pip", "install", "--disable-pip-version-check",
         "-r", ROOT / "requirements-build.txt"])
    return python


def build() -> None:
    python = ensure_venv()
    for folder in (DIST_DIR, WORK_DIR, SPEC_DIR):
        shutil.rmtree(_inside_build_root(folder), ignore_errors=True)
    cmd = [
        python, "-m", "PyInstaller", "--noconfirm", "--clean",
        "--onedir", "--noconsole", "--name", APP_NAME,
        "--distpath", DIST_DIR, "--workpath", WORK_DIR, "--specpath", SPEC_DIR,
    ]
    for name in HIDDEN_IMPORTS:
        cmd += ["--hidden-import", name]
    cmd.append(ROOT / ENTRY)
    run(cmd)
    for name in SIDECAR_FILES:
        shutil.copy2(ROOT / name, OUT_DIR / name)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_checksums() -> None:
    if not OUT_DIR.is_dir():
        raise SystemExit(f"no build output at {OUT_DIR}; run build.py first")
    lines = [
        f"{sha256_file(path)}  {path.relative_to(OUT_DIR).as_posix()}"
        for path in sorted(OUT_DIR.rglob("*")) if path.is_file()
    ]
    SUMS_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    manifest = hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()
    exe = OUT_DIR / f"{APP_NAME}.exe"
    if exe.is_file():
        print(f"SHA-256 {exe.name}: {sha256_file(exe).upper()}")
    print(f"SHA-256 manifest of {len(lines)} files: {manifest.upper()}")
    print(f"per-file sums: {SUMS_PATH}")


def scan_bytes(data: bytes, needles=FORBIDDEN):
    """Return [(needle, encoding)] found in *data*, case-insensitive."""
    lowered = data.lower()
    hits = []
    for needle in needles:
        text = needle.lower()
        if text.encode("ascii") in lowered:
            hits.append((needle, "ascii/utf-8"))
        if text.encode("utf-16-le") in lowered:
            hits.append((needle, "utf-16le"))
    return hits


def scan_paths(paths, base: Path):
    found = []
    for path in paths:
        for needle, encoding in scan_bytes(path.read_bytes()):
            found.append((path.relative_to(base).as_posix(), needle, encoding))
    return found


def scan() -> int:
    if not OUT_DIR.is_dir():
        raise SystemExit(f"no build output at {OUT_DIR}; run build.py first")
    output_files = [p for p in sorted(OUT_DIR.rglob("*")) if p.is_file()]
    source_files = [ROOT / name for name in BUNDLED_SOURCES]
    hits = scan_paths(output_files, OUT_DIR) + scan_paths(source_files, ROOT)
    print(f"scanned {len(output_files)} output files and {len(source_files)} bundled sources "
          f"for {', '.join(FORBIDDEN)}")
    for rel, needle, encoding in hits:
        print(f"HIT: {needle!r} ({encoding}) in {rel}")
    print("scan result: " + ("FAIL" if hits else "PASS (0 hits)"))
    return 1 if hits else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Valet Bridge (onedir, noconsole).")
    parser.add_argument("--scan-only", action="store_true",
                        help="skip the build; hash and scan the existing output")
    args = parser.parse_args()
    if not args.scan_only:
        build()
    write_checksums()
    return scan()


if __name__ == "__main__":
    raise SystemExit(main())
