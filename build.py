#!/usr/bin/env python3
"""Build a self-contained Windows ZIP for Valet Bridge.

The package is staged under tmp/valet-package-build, separate from the
production binaries, dist/, and previous F8 build outputs.
"""

import argparse
import hashlib
import shutil
import subprocess
import sys
import venv
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
APP_NAME = "Valet Bridge"
BUILD_ROOT = ROOT / "tmp" / "valet-package-build"
BUILD_MARKER = BUILD_ROOT / ".valet-build-root"
VENV_DIR = BUILD_ROOT / ".venv"
RAW_DIST_DIR = BUILD_ROOT / "raw-dist"
WORK_DIR = BUILD_ROOT / "work"
SPEC_DIR = BUILD_ROOT / "spec"
PACKAGE_DIR = BUILD_ROOT / "package" / APP_NAME
ARCHIVE_PATH = BUILD_ROOT / "Valet-Bridge-Windows-x64.zip"
SUMS_PATH = BUILD_ROOT / "SHA256SUMS.txt"
EXTENSION_DIR = ROOT / "valet-extension"

HIDDEN_IMPORTS = (
    "pystray._win32",
    "win32event",
    "win32job",
    "win32api",
    "winerror",
)
WORD_HIDDEN_IMPORTS = (
    "pythoncom",
    "pywintypes",
    "win32com.client",
)
BUNDLED_SOURCES = (
    "tray_app.py",
    "bridge.py",
    "valet_autostart.py",
    "valet_config.py",
    "valet_lifecycle.py",
    "vscode_mcp.py",
    "word_mcp.py",
    "word_presets.py",
    "config.example.json",
)
REQUIRED_PACKAGE_FILES = (
    "Valet Bridge.exe",
    "vscode_mcp.exe",
    "word_mcp.exe",
    "config.example.json",
    "valet-extension/manifest.json",
    "README.md",
    "LICENSE",
)
EXCLUDED_PARTS = {".git", ".venv", "__pycache__", "logs"}
FORBIDDEN = ("snapgent",)


def _inside_build_root(path: Path) -> Path:
    resolved = path.resolve()
    resolved.relative_to(BUILD_ROOT.resolve())
    return resolved


def _prepare_build_root() -> None:
    if BUILD_ROOT.exists() and not BUILD_MARKER.is_file():
        raise SystemExit(
            f"Refusing to use existing unmarked build folder: {BUILD_ROOT}"
        )
    BUILD_ROOT.mkdir(parents=True, exist_ok=True)
    BUILD_MARKER.touch(exist_ok=True)

    if PACKAGE_DIR.exists() and (
        (PACKAGE_DIR / "config.json").exists() or (PACKAGE_DIR / "logs").exists()
    ):
        raise SystemExit(
            f"Refusing to replace a package folder containing runtime data: {PACKAGE_DIR}"
        )

    for folder in (RAW_DIST_DIR, WORK_DIR, SPEC_DIR, PACKAGE_DIR.parent):
        target = _inside_build_root(folder)
        if target.exists():
            shutil.rmtree(target)
    for path in (ARCHIVE_PATH, SUMS_PATH):
        target = _inside_build_root(path)
        if target.is_file():
            target.unlink()


def run(cmd) -> None:
    text = [str(part) for part in cmd]
    print("+ " + subprocess.list2cmdline(text), flush=True)
    result = subprocess.run(text, cwd=str(ROOT))
    if result.returncode != 0:
        print(
            f"FAILED (exit {result.returncode}): {subprocess.list2cmdline(text)}",
            file=sys.stderr,
        )
        raise SystemExit(result.returncode)


def venv_python() -> Path:
    return VENV_DIR / "Scripts" / "python.exe"


def ensure_venv() -> str:
    if sys.platform != "win32":
        raise SystemExit("The Windows package must be built on Windows.")
    if not venv_python().exists():
        print(f"creating isolated venv: {VENV_DIR}", flush=True)
        venv.EnvBuilder(with_pip=True).create(str(_inside_build_root(VENV_DIR)))
    python = str(venv_python())
    run(
        [
            python,
            "-m",
            "pip",
            "install",
            "--disable-pip-version-check",
            "-r",
            ROOT / "requirements-build.txt",
        ]
    )
    return python


def _build_executable(
    python: str,
    entry: str,
    name: str,
    work_name: str,
    *,
    onefile: bool,
    console: bool,
    hidden_imports=(),
) -> None:
    mode = "--onefile" if onefile else "--onedir"
    cmd = [
        python,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        mode,
        "--name",
        name,
        "--distpath",
        RAW_DIST_DIR,
        "--workpath",
        WORK_DIR / work_name,
        "--specpath",
        SPEC_DIR / work_name,
    ]
    if not console:
        cmd.append("--noconsole")
    for module in hidden_imports:
        cmd.extend(["--hidden-import", module])
    cmd.append(ROOT / entry)
    run(cmd)


def _copy_package_files() -> None:
    app_output = RAW_DIST_DIR / APP_NAME
    if not app_output.is_dir():
        raise SystemExit(f"PyInstaller did not create the app folder: {app_output}")
    shutil.copytree(app_output, PACKAGE_DIR)

    for executable in ("vscode_mcp.exe", "word_mcp.exe"):
        source = RAW_DIST_DIR / executable
        if not source.is_file():
            raise SystemExit(f"PyInstaller did not create {source}")
        shutil.copy2(source, PACKAGE_DIR / executable)

    shutil.copy2(ROOT / "config.example.json", PACKAGE_DIR / "config.example.json")
    shutil.copy2(ROOT / "README.md", PACKAGE_DIR / "README.md")
    shutil.copy2(ROOT / "LICENSE", PACKAGE_DIR / "LICENSE")
    shutil.copytree(EXTENSION_DIR, PACKAGE_DIR / "valet-extension")


def _required_package_paths(package_dir: Path):
    return [package_dir / Path(relative) for relative in REQUIRED_PACKAGE_FILES]


def validate_package(package_dir: Path) -> None:
    missing = [path.relative_to(package_dir).as_posix() for path in _required_package_paths(package_dir) if not path.is_file()]
    if missing:
        raise SystemExit("Package is missing required files: " + ", ".join(missing))


def create_archive(package_dir: Path, archive_path: Path) -> None:
    validate_package(package_dir)
    archive_path.parent.mkdir(parents=True, exist_ok=True)
    if archive_path.exists():
        archive_path.unlink()
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(package_dir.rglob("*")):
            if path.is_symlink():
                raise SystemExit(f"Refusing to package symlink: {path}")
            if not path.is_file():
                continue
            relative = path.relative_to(package_dir)
            if EXCLUDED_PARTS.intersection(relative.parts):
                continue
            if path.name == "config.json" or path.suffix.lower() in {".pyc", ".pyo", ".log"}:
                continue
            archive.write(path, (package_dir.name + "/" + relative.as_posix()))


def build() -> None:
    _prepare_build_root()
    python = ensure_venv()

    _build_executable(
        python,
        "tray_app.py",
        APP_NAME,
        "tray",
        onefile=False,
        console=False,
        hidden_imports=HIDDEN_IMPORTS,
    )
    _build_executable(
        python,
        "vscode_mcp.py",
        "vscode_mcp",
        "vscode-mcp",
        onefile=True,
        console=True,
    )
    _build_executable(
        python,
        "word_mcp.py",
        "word_mcp",
        "word-mcp",
        onefile=True,
        console=True,
        hidden_imports=WORD_HIDDEN_IMPORTS,
    )

    _copy_package_files()
    validate_package(PACKAGE_DIR)
    create_archive(PACKAGE_DIR, ARCHIVE_PATH)
    print(f"Windows package: {ARCHIVE_PATH}")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_checksums() -> None:
    validate_package(PACKAGE_DIR)
    if not ARCHIVE_PATH.is_file():
        raise SystemExit(f"no package archive at {ARCHIVE_PATH}; run build.py first")
    targets = [
        path
        for path in sorted(PACKAGE_DIR.rglob("*"))
        if path.is_file()
        and not path.is_symlink()
        and not EXCLUDED_PARTS.intersection(path.relative_to(PACKAGE_DIR).parts)
        and path.name != "config.json"
        and path.suffix.lower() not in {".pyc", ".pyo", ".log"}
    ]
    lines = [
        f"{sha256_file(path)}  package/{APP_NAME}/{path.relative_to(PACKAGE_DIR).as_posix()}"
        for path in targets
    ]
    lines.append(f"{sha256_file(ARCHIVE_PATH)}  {ARCHIVE_PATH.name}")
    SUMS_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"SHA-256 {ARCHIVE_PATH.name}: {sha256_file(ARCHIVE_PATH).upper()}")
    print(f"SHA-256 manifest of {len(lines)} files: {SUMS_PATH}")


def scan() -> int:
    validate_package(PACKAGE_DIR)
    sources = [ROOT / name for name in BUNDLED_SOURCES]
    executables = [
        PACKAGE_DIR / "Valet Bridge.exe",
        PACKAGE_DIR / "vscode_mcp.exe",
        PACKAGE_DIR / "word_mcp.exe",
    ]
    hits = []
    for path in executables + sources:
        data = path.read_bytes().lower()
        for needle in FORBIDDEN:
            if needle.encode("ascii") in data or needle.encode("utf-16-le") in data:
                hits.append(path.name)
    print(
        f"scanned {len(executables)} executables and {len(sources)} bundled sources "
        f"for {', '.join(FORBIDDEN)}"
    )
    for name in hits:
        print(f"HIT: forbidden project name in {name}")
    print("scan result: " + ("FAIL" if hits else "PASS (0 hits)"))
    return 1 if hits else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the Valet Bridge Windows ZIP.")
    parser.add_argument(
        "--scan-only",
        action="store_true",
        help="skip building and verify the existing package",
    )
    args = parser.parse_args()
    if not args.scan_only:
        build()
    write_checksums()
    return scan()


if __name__ == "__main__":
    raise SystemExit(main())
