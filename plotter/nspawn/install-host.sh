#!/usr/bin/env bash
# Install nspawn settings for lego-plotter on VLAN 11 (eno1.11).
# Run as root on the machine with local Bluetooth (e.g. cod).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

if [[ "$(id -u)" -ne 0 ]]; then
  echo "Run as root: sudo $0" >&2
  exit 1
fi

# VLAN 11 may already exist on this host (same pattern as junco).
if [[ ! -f /etc/systemd/network/eno1.11.netdev ]]; then
  install -D -m 644 "$SCRIPT_DIR/host/eno1.11.netdev" /etc/systemd/network/eno1.11.netdev
  install -D -m 644 "$SCRIPT_DIR/host/eno1.11.network" /etc/systemd/network/eno1.11.network
  echo "Installed eno1.11 network definitions."
else
  echo "eno1.11 network already configured — skipping netdev/network install."
fi

install -D -m 644 "$SCRIPT_DIR/host/lego-plotter.nspawn" /etc/systemd/nspawn/lego-plotter.nspawn

ROOT="/srv/container/lego-plotter"
if [[ -d "$ROOT" && ! -e /var/lib/machines/lego-plotter ]]; then
  ln -sf "$ROOT" /var/lib/machines/lego-plotter
fi

systemctl restart systemd-networkd
networkctl reload 2>/dev/null || true
networkctl up eno1.11 2>/dev/null || echo "Note: bring up eno1.11 manually if parent eno1 is down"

echo "Host config installed."
echo "Start container: systemctl enable --now systemd-nspawn@lego-plotter.service"
