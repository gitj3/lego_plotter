# Live drawing → LEGO Mindstorms 51515 plotter

A child-friendly iPad web canvas streams finger strokes to a Python backend, which maps coordinates through a kinematics model and drives the plotter over Bluetooth (LEGO Wireless Protocol v3).

## Quick start

```bash
source /home/ej3/dev/toys/lego/.venv/bin/activate
cd /home/ej3/dev/toys/lego/plotter
./run.sh
```

Open `http://<your-linux-pc-ip>:8765` on the iPad (same Wi‑Fi). Draw on the white canvas.

Default mode is **simulation** (`hub.simulate: true` in `config.yaml`) so you can test the UI without the hub.

## Connect the real hub

1. Build the small XY pen plotter; note which motor is on port **A** (paper/X), **B** (arm/Y), **C** (pen).
2. Turn the hub on and **quit** the LEGO Robot Inventor app (only one BLE client at a time).
3. Press the hub **center button** when the server connects if pairing is requested.
4. Edit `config.yaml`:
   - Set `hub.simulate: false`
   - Optionally set `hub.name` to your hub’s Bluetooth name
   - Calibrate `kinematics.cartesian.x/y.mm_per_degree` and pen angles
5. Restart `./run.sh`

## Calibration

1. Mark the usable drawing area on paper (e.g. 180×120 mm).
2. Set `kinematics.workspace` to match.
3. Jog each motor from the LEGO app and measure mm moved per degree → update `mm_per_degree`.
4. Set `pen.up_deg` / `pen.down_deg` so the pen clears the paper when up and marks when down.
5. If an axis moves backward, set `invert: true` for that axis.

Draw a square on the iPad and compare to the robot; tweak until it matches.

## Architecture

```
iPad browser (canvas + WebSocket)
        ↓ normalized (0–1) stroke points
FastAPI server (plotter/server.py)
        ↓ mm workspace coords
Kinematics (cartesian or two_link)
        ↓ motor degrees
LWP3 BLE client → Robot Inventor hub
```

- **Cartesian** (`kinematics.type: cartesian`): paper feed + pen arm (default for the small plotter).
- **Two-link** (`kinematics.type: two_link`): planar arm IK for alternate builds.

Open-loop control: absolute `GotoAbsolutePosition` commands at `motion.send_rate_hz` with point coalescing via `motion.min_step_mm`.

## Running in systemd-nspawn (VLAN 11) on `cod`

Bluetooth must be **local to the host**. Deploy on **`cod`** (not this machine if BLE is remote):

```bash
cd nspawn
sudo ./bootstrap.sh
sudo ./install-host.sh
sudo systemctl enable --now systemd-nspawn@lego-plotter.service
```

See [nspawn/README.md](nspawn/README.md) for sync from junco, IP discovery, and Bluetooth notes.

## Config reference

| Key | Meaning |
|-----|---------|
| `hub.simulate` | Log commands instead of BLE |
| `kinematics.workspace` | Physical drawing size in mm |
| `kinematics.cartesian.*_port` | Hub port IDs (0=A, 1=B, 2=C) |
| `motion.send_rate_hz` | Max commands per second to hub |
| `motion.min_step_mm` | Skip points closer than this |
| `server.port` | HTTP/WebSocket port (8765) |

## Troubleshooting

- **Hub not found**: Bluetooth on Linux, hub awake, LEGO app closed, try pressing hub button during connect.
- **Drawing mirrored**: toggle `invert` on X or Y.
- **Robot lags**: raise `send_rate_hz` or lower `min_step_mm` (may overload BLE).
- **Out of reach** (two-link): shrink workspace or adjust link lengths in config.
