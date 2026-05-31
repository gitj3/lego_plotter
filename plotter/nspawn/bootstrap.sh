#!/usr/bin/env bash
# Create Arch rootfs for lego-plotter at /srv/container/lego-plotter
# Run as root on the host.
set -euo pipefail

ROOT="${ROOT:-/srv/container/lego-plotter}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
LEGO_SRC="$(cd "$SCRIPT_DIR/../.." && pwd)"

if [[ "$(id -u)" -ne 0 ]]; then
  echo "Run as root: sudo $0" >&2
  exit 1
fi

if [[ ! -f /etc/pacman.conf ]]; then
  echo "pacman.conf not found — is this Arch?" >&2
  exit 1
fi

if [[ -d "$ROOT/usr" ]]; then
  echo "Container root $ROOT already exists; remove it first to recreate." >&2
  exit 1
fi

mkdir -p "$ROOT"
pacstrap -c "$ROOT" base systemd systemd-networkd systemd-resolved \
  python python-pip bluez dbus dbus-broker iproute2

arch-chroot "$ROOT" /bin/bash -euo pipefail <<'CHROOT'
ln -sf /usr/share/zoneinfo/UTC /etc/localtime
hwclock --systohc 2>/dev/null || true
echo lego-plotter > /etc/hostname
systemctl enable systemd-networkd systemd-resolved
CHROOT

install -D -m 644 "$SCRIPT_DIR/container/10-host0.network" \
  "$ROOT/etc/systemd/network/10-host0.network"
install -D -m 644 "$SCRIPT_DIR/container/lego-plotter-setup.service" \
  "$ROOT/etc/systemd/system/lego-plotter-setup.service"
install -D -m 644 "$SCRIPT_DIR/container/lego-plotter.service" \
  "$ROOT/etc/systemd/system/lego-plotter.service"

arch-chroot "$ROOT" systemctl enable lego-plotter-setup.service lego-plotter.service

mkdir -p "$ROOT/lego"
# Placeholder until nspawn bind-mounts the live tree at runtime.
echo "$LEGO_SRC" > "$ROOT/lego/.bind-source"

echo ""
echo "Container root created at $ROOT"
echo "Next: sudo $SCRIPT_DIR/install-host.sh && sudo systemctl enable --now systemd-nspawn@lego-plotter.service"
