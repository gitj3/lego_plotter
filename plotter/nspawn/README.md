# LEGO plotter in systemd-nspawn (VLAN / network 11)

Run the plotter on **network ID 11** (`eno1.11`) on a host with **local Bluetooth** (e.g. `cod` next to the Mindstorms hub). The container gets a `host0` interface via macvlan on that VLAN; the web UI is reachable from other devices on VLAN 11 (e.g. an iPad). Bluetooth uses the **host** BlueZ stack via the system D-Bus socket.

> This does not run on remote machines without local BLE. Deploy on `cod` (or similar), not on `junco`.

## Prerequisites

- Arch host with `systemd-nspawn`, `pacman`, `systemd-networkd`
- Parent interface `eno1` up
- `eno1.11` (VLAN 11) — often already present; `install-host.sh` skips netdev install if so
- Host `bluetooth` / `bluetoothd` running

## One-time setup on cod

```bash
cd ~/dev/toys/lego/plotter/nspawn

sudo ./bootstrap.sh
sudo ./install-host.sh
sudo systemctl enable --now systemd-nspawn@lego-plotter.service
```

On first boot the container runs `lego-plotter-setup.service`, which creates `/lego/.venv` and installs `requirements.txt` from the bind-mounted tree.

## Configuration

| File | Role |
|------|------|
| `host/eno1.11.netdev` | Host VLAN 11 on `eno1` (installed if missing) |
| `host/eno1.11.network` | DHCP on `eno1.11` |
| `host/lego-plotter.nspawn` | Bind `~/dev/toys/lego`, attach veth to `eno1.11`, D-Bus for BLE |
| `container/10-host0.network` | DHCP inside container on `host0` |
| `container/lego-plotter.service` | Runs `python -m plotter` |

Edit `host/lego-plotter.nspawn` if the LEGO tree is not at `/home/ej3/dev/toys/lego`.

Set `hub.simulate: false` in `plotter/config.yaml` when the hub should connect over host Bluetooth.

## Usage

```bash
machinectl status lego-plotter
machinectl shell lego-plotter -- ip -4 addr show host0
machinectl shell lego-plotter -- journalctl -u lego-plotter -f

# iPad on VLAN 11:
# http://<container-ip>:8765
```

## Sync from junco

From a machine that has the repo (e.g. junco):

```bash
rsync -av --exclude '.venv' ~/dev/toys/lego/ cod:~/dev/toys/lego/
```

Then run the one-time setup on `cod` as above.

## Teardown

```bash
sudo systemctl disable --now systemd-nspawn@lego-plotter.service
sudo rm -f /var/lib/machines/lego-plotter
```
