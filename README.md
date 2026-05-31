# LEGO projects

Shared Python environment for LEGO Mindstorms / SPIKE work.

**Runtime host:** `cod` (`~/dev/toys/lego`) — local Bluetooth for the Mindstorms hub.  
**Development copy:** may also exist on `junco`; sync with rsync (see `plotter/nspawn/README.md`).

## Setup

```bash
cd /home/ej3/dev/toys/lego
python -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -r requirements.txt
```

## Daily use

```bash
source /home/ej3/dev/toys/lego/.venv/bin/activate
```

Place individual projects (e.g. `plotter/`) as subdirectories here and run them with this venv active.

### Plotter

Live iPad drawing → Mindstorms 51515 plotter:

```bash
cd plotter && ./run.sh
```

To reproduce the exact installed versions:

```bash
pip install -r requirements.lock.txt
```
