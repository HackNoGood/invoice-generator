#!/usr/bin/env bash
set -euo pipefail

# Simple build script for creating a single-file executable.
# Usage:
#   ./build.sh           # build native executable for current OS
#   ./build.sh obf       # run PyArmor obfuscation before building

SCRIPT="invoice-generator.py"
OUTNAME="InvoiceGenerator"
VENV_DIR=".venv_build"

if [ ! -f "$SCRIPT" ]; then
  echo "Error: $SCRIPT not found in $(pwd)"
  exit 1
fi

# Create venv and install requirements
python3 -m venv "$VENV_DIR"
. "$VENV_DIR/bin/activate"
python3 -m pip install --upgrade pip
pip install -r requirements.txt

MODE="native"
if [ "${1-}" = "obf" ]; then
  MODE="obf"
fi

# Clean previous builds
rm -rf build dist __pycache__ obf_dist

if [ "$MODE" = "obf" ]; then
  # Obfuscate source into obf_dist, then build
  pyarmor obfuscate --recursive --output obf_dist "$SCRIPT"
  pyinstaller --onefile --noconsole --name "$OUTNAME" obf_dist/$(basename "$SCRIPT")
  echo "Built obfuscated executable -> dist/$OUTNAME"
fi
else
  pyinstaller --onefile --noconsole --name "$OUTNAME" "$SCRIPT"
  echo "Built native executable -> dist/$OUTNAME"
fi

# Deactivate venv
deactivate || true

echo "Done. See dist/ for the artifact."