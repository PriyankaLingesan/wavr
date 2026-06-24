#!/usr/bin/env bash
# =============================================================================
# build_macos.sh
# Builds AI-Virtual-Mouse.app (macOS) — end users need no Python install.
#
# Usage:   chmod +x build_macos.sh && ./build_macos.sh
# Output:  dist/AI-Virtual-Mouse.app
#          dist/AI-Virtual-Mouse-macos.zip
# =============================================================================
set -euo pipefail
cd "$(dirname "$0")"

echo ""
echo "============================================"
echo "  AI Virtual Mouse - macOS Build"
echo "============================================"
echo ""

# --- Locate Python ----------------------------------------------------------
if command -v python3 >/dev/null 2>&1; then
  PYTHON="python3"
else
  echo "[ERROR] Python 3.9+ is required. Install it from https://www.python.org/ or 'brew install python'."
  exit 1
fi

# --- Check Node -------------------------------------------------------------
if ! command -v npm >/dev/null 2>&1; then
  echo "[ERROR] Node.js/npm is required. Install from https://nodejs.org/ or 'brew install node'."
  exit 1
fi

# --- Build virtual environment ---------------------------------------------
if [ ! -d ".venv" ]; then
  echo "Creating virtual environment..."
  "$PYTHON" -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate

# --- Run the orchestrator ---------------------------------------------------
python build_exe.py

echo ""
echo "============================================"
echo "  Build finished successfully!"
echo "  App:     dist/AI-Virtual-Mouse.app"
echo "  Archive: dist/AI-Virtual-Mouse-macos.zip"
echo "============================================"
echo ""
echo "NOTE: On first launch, grant Camera and Accessibility permissions under"
echo "      System Settings > Privacy & Security. Right-click the app and choose"
echo "      'Open' to bypass the unidentified-developer warning if it appears."
