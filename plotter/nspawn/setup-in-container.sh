#!/usr/bin/env bash
# Run once inside the container (or via lego-plotter-setup.service).
set -euo pipefail

LEGO_ROOT="${LEGO_ROOT:-/lego}"
VENV="${LEGO_ROOT}/.venv"

if [[ ! -d "$VENV" ]]; then
  python -m venv "$VENV"
  "$VENV/bin/pip" install -U pip
fi

"$VENV/bin/pip" install -r "${LEGO_ROOT}/requirements.txt"

echo "Plotter venv ready at $VENV"
