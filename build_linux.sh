#!/usr/bin/env bash
# =============================================================================
# build_linux.sh
# Builds the AI-Virtual-Mouse Linux executable — no Python needed by end users.
#
# Usage:   chmod +x build_linux.sh && ./build_linux.sh
# Output:  dist/AI-Virtual-Mouse/AI-Virtual-Mouse
#          dist/AI-Virtual-Mouse-linux.zip
# =============================================================================
set -euo pipefail
cd "$(dirname "$0")"

echo ""
echo "============================================"
echo "  AI Virtual Mouse - Linux Build"
echo "============================================"
echo ""

# --- Locate Python ----------------------------------------------------------
if command -v python3 >/dev/null 2>&1; then
  PYTHON="python3"
else
  echo "[ERROR] Python 3.9+ is required. e.g. 'sudo apt install python3 python3-venv'."
  exit 1
fi

# --- Check Node -------------------------------------------------------------
if ! command -v npm >/dev/null 2>&1; then
  echo "[ERROR] Node.js/npm is required. e.g. 'sudo apt install nodejs npm'."
  exit 1
fi

# --- System libraries hint (OpenCV/PyAutoGUI need these at runtime) ---------
echo "Tip: if the app fails to start, install runtime libs:"
echo "     sudo apt install -y libgl1 libglib2.0-0 scrot python3-tk"
echo ""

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
echo "  Executable: dist/AI-Virtual-Mouse/AI-Virtual-Mouse"
echo "  Archive:    dist/AI-Virtual-Mouse-linux.zip"
echo "============================================"
echo ""
echo "NOTE: X11 is required for mouse control. On Wayland, run under XWayland."
