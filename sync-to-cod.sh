#!/usr/bin/env bash
# Push lego tree to cod (excludes venv — created on cod in container or locally).
set -euo pipefail
SRC="${1:-$HOME/dev/toys/lego}"
DEST="cod:~/dev/toys/lego/"
rsync -avz --delete \
  --exclude '.venv/' \
  --exclude '__pycache__/' \
  --exclude '*.pyc' \
  "$SRC/" "$DEST"
echo "Synced to cod:~/dev/toys/lego/"
echo "On cod: cd ~/dev/toys/lego/plotter/nspawn && sudo ./bootstrap.sh && sudo ./install-host.sh"
