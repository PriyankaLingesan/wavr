# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec for the AI Virtual Mouse & Gesture Control System.

Bundles:
    * the FastAPI backend (entrypoint: backend/main.py),
    * MediaPipe's model assets (.tflite / .binarypb) — these are NOT picked up
      automatically and the app crashes at runtime without them,
    * the built React dashboard (frontend/dist) as ``frontend_dist``.

Build with::

    pyinstaller virtual_mouse.spec

The build_*.{bat,sh} scripts and build_exe.py call this automatically after
installing dependencies and building the frontend.
"""

import os
import sys

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

block_cipher = None

PROJECT_ROOT = os.path.abspath(os.getcwd())
BACKEND_DIR = os.path.join(PROJECT_ROOT, "backend")
FRONTEND_DIST = os.path.join(PROJECT_ROOT, "frontend", "dist")

# --- Data files ------------------------------------------------------------
datas = []

# MediaPipe ships its solution models as package data; collect them all.
datas += collect_data_files("mediapipe", include_py_files=False)

# Bundle the built frontend if it exists (served by FastAPI at runtime).
if os.path.isdir(FRONTEND_DIST):
    datas.append((FRONTEND_DIST, "frontend_dist"))
else:
    print("WARNING: frontend/dist not found — packaging API only. "
          "Run `npm run build` in frontend/ first for the full app.")

# --- Hidden imports --------------------------------------------------------
hiddenimports = []
hiddenimports += collect_submodules("mediapipe")
hiddenimports += collect_submodules("uvicorn")
hiddenimports += [
    "uvicorn.logging",
    "uvicorn.loops.auto",
    "uvicorn.protocols.http.auto",
    "uvicorn.protocols.websockets.auto",
    "uvicorn.protocols.websockets.websockets_impl",
    "uvicorn.lifespan.on",
    "websockets.legacy",
    "websockets.legacy.server",
    "engineio.async_drivers.threading",
]

a = Analysis(
    [os.path.join("backend", "main.py")],
    pathex=[BACKEND_DIR],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib", "pytest"],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="AI-Virtual-Mouse",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,  # GUI app: no console window on Windows
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="AI-Virtual-Mouse",
)

# --- macOS .app bundle -----------------------------------------------------
if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name="AI-Virtual-Mouse.app",
        icon=None,
        bundle_identifier="com.aivirtualmouse.gesturecontrol",
        info_plist={
            "CFBundleName": "AI Virtual Mouse",
            "CFBundleDisplayName": "AI Virtual Mouse",
            "CFBundleShortVersionString": "1.0.0",
            "CFBundleVersion": "1.0.0",
            "NSHighResolutionCapable": True,
            # Required so macOS prompts the user for camera/accessibility access.
            "NSCameraUsageDescription":
                "AI Virtual Mouse uses your camera to track hand gestures.",
            "NSAppleEventsUsageDescription":
                "AI Virtual Mouse controls the mouse and keyboard via gestures.",
        },
    )
