#!/usr/bin/env python3
"""
build_exe.py
============
Cross-platform build orchestrator for the AI Virtual Mouse desktop app.

It performs the full pipeline end-to-end so a maintainer can produce a
distributable with a single command::

    python build_exe.py

Steps:
    1. Verify Python / Node toolchain.
    2. Install Python dependencies (backend/requirements.txt).
    3. Install frontend npm dependencies and build the React app (frontend/dist).
    4. Run PyInstaller against ``virtual_mouse.spec``.
    5. Zip the resulting ``dist/AI-Virtual-Mouse`` (or .app) into a
       platform-named archive under ``dist/``.

The platform-specific wrapper scripts (build_windows.bat / build_macos.sh /
build_linux.sh) simply call this file.
"""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
DIST = ROOT / "dist"


def log(msg: str) -> None:
    print(f"\n\033[1;36m==> {msg}\033[0m", flush=True)


def run(cmd, cwd: Path | None = None, shell: bool = False) -> None:
    """Run a subprocess, streaming output, and abort the build on failure."""
    printable = cmd if isinstance(cmd, str) else " ".join(map(str, cmd))
    print(f"   $ {printable}", flush=True)
    result = subprocess.run(cmd, cwd=str(cwd) if cwd else None, shell=shell)
    if result.returncode != 0:
        sys.exit(f"Command failed ({result.returncode}): {printable}")


def which_or_die(executable: str, hint: str) -> str:
    path = shutil.which(executable)
    if not path:
        sys.exit(f"'{executable}' not found on PATH. {hint}")
    return path


def check_toolchain() -> tuple[str, str]:
    log("Checking toolchain")
    if sys.version_info < (3, 9):
        sys.exit("Python 3.9+ is required.")
    npm = which_or_die("npm", "Install Node.js from https://nodejs.org/ (LTS).")
    print(f"   Python : {sys.version.split()[0]}")
    print(f"   npm    : {npm}")
    return sys.executable, npm


def install_python_deps(python: str) -> None:
    log("Installing Python dependencies")
    run([python, "-m", "pip", "install", "--upgrade", "pip"])
    run([python, "-m", "pip", "install", "-r", str(BACKEND / "requirements.txt")])


def build_frontend(npm: str) -> None:
    log("Building React frontend")
    if not FRONTEND.exists():
        sys.exit(f"Frontend directory not found: {FRONTEND}")
    # `npm ci` is reproducible but requires a lockfile; fall back to install.
    if (FRONTEND / "package-lock.json").exists():
        run([npm, "ci"], cwd=FRONTEND)
    else:
        run([npm, "install"], cwd=FRONTEND)
    run([npm, "run", "build"], cwd=FRONTEND)
    if not (FRONTEND / "dist").is_dir():
        sys.exit("Frontend build did not produce a dist/ directory.")


def run_pyinstaller(python: str) -> None:
    log("Packaging with PyInstaller")
    # Clean previous artifacts for a deterministic build.
    for d in (ROOT / "build", DIST):
        if d.exists():
            shutil.rmtree(d, ignore_errors=True)
    run([python, "-m", "PyInstaller", "--noconfirm", "virtual_mouse.spec"], cwd=ROOT)


def package_artifact() -> Path:
    log("Creating distributable archive")
    system = platform.system().lower()
    if system == "darwin":
        target = DIST / "AI-Virtual-Mouse.app"
        archive = DIST / "AI-Virtual-Mouse-macos.zip"
    elif system == "windows":
        target = DIST / "AI-Virtual-Mouse"
        archive = DIST / "AI-Virtual-Mouse-windows.zip"
    else:
        target = DIST / "AI-Virtual-Mouse"
        archive = DIST / "AI-Virtual-Mouse-linux.zip"

    if not target.exists():
        sys.exit(f"Expected build output not found: {target}")

    if archive.exists():
        archive.unlink()

    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zf:
        for file in target.rglob("*"):
            zf.write(file, file.relative_to(DIST))
    print(f"   Archive: {archive}")
    return archive


def main() -> None:
    log(f"AI Virtual Mouse build — {platform.system()} {platform.machine()}")
    python, npm = check_toolchain()
    install_python_deps(python)
    build_frontend(npm)
    run_pyinstaller(python)
    archive = package_artifact()
    log("Build complete")
    print(f"\nDistributable ready:\n   {archive}\n")
    print("Unzip it and run the executable inside — no Python required.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("\nBuild cancelled.")
