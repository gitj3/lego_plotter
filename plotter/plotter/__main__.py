from __future__ import annotations

import argparse
import asyncio
import logging
from pathlib import Path

import uvicorn

from plotter.config import load_config
from plotter.lwp3_hub import MindstormsHub
from plotter.pipeline import StrokePipeline
from plotter.server import create_app

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("plotter")


async def _bootstrap(cfg_path: Path | None) -> tuple:
    cfg = load_config(cfg_path)
    hub = MindstormsHub(cfg)
    pipeline = StrokePipeline(cfg, hub)
    try:
        await hub.connect()
    except Exception as exc:
        logger.warning("Hub connect failed (%s) — running in degraded mode", exc)
    pipeline.start()
    return cfg, hub, pipeline


def main() -> None:
    parser = argparse.ArgumentParser(description="LEGO plotter web UI + Bluetooth backend")
    parser.add_argument(
        "-c",
        "--config",
        type=Path,
        default=None,
        help="Path to config.yaml",
    )
    args = parser.parse_args()

    cfg, hub, pipeline = asyncio.run(_bootstrap(args.config))
    app = create_app(cfg, hub, pipeline)

    logger.info(
        "Open http://<this-machine-ip>:%s on the iPad (same Wi‑Fi)",
        cfg.server.port,
    )
    uvicorn.run(app, host=cfg.server.host, port=cfg.server.port, log_level="info")


if __name__ == "__main__":
    main()
