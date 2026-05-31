from __future__ import annotations

import json
import logging
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from plotter.config import AppConfig
from plotter.lwp3_hub import MindstormsHub
from plotter.pipeline import StrokePipeline

logger = logging.getLogger(__name__)

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


def create_app(cfg: AppConfig, hub: MindstormsHub, pipeline: StrokePipeline) -> FastAPI:
    app = FastAPI(title="LEGO Plotter")

    @app.on_event("shutdown")
    async def shutdown() -> None:
        await pipeline.stop()
        await hub.disconnect()

    @app.get("/")
    async def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/api/status")
    async def status() -> dict:
        snap = pipeline.snapshot()
        return {
            "hub": snap["hub"],
            "simulate": cfg.hub.simulate,
            "kinematics": cfg.kinematics.type,
            "workspace_mm": {
                "w": cfg.kinematics.workspace.width_mm,
                "h": cfg.kinematics.workspace.height_mm,
            },
            "last_mm": snap["last_mm"],
            "queue_size": snap["queue_size"],
        }

    @app.websocket("/ws")
    async def websocket_endpoint(ws: WebSocket) -> None:
        await ws.accept()
        await ws.send_json({"type": "status", "hub": hub.status_label})
        try:
            while True:
                raw = await ws.receive_text()
                try:
                    msg = json.loads(raw)
                except json.JSONDecodeError:
                    continue
                await _handle_message(msg, pipeline, ws)
        except WebSocketDisconnect:
            logger.info("Client disconnected")
        except Exception:
            logger.exception("WebSocket error")

    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    return app


async def _handle_message(msg: dict, pipeline: StrokePipeline, ws: WebSocket) -> None:
    kind = msg.get("type")
    if kind == "ping":
        await ws.send_json({"type": "pong", **pipeline.snapshot()})
        return
    if kind == "stroke":
        action = msg.get("action")
        x = float(msg.get("x", 0))
        y = float(msg.get("y", 0))
        if action == "start":
            await pipeline.enqueue_norm(x, y, pen_down=True)
        elif action == "move":
            await pipeline.enqueue_norm(x, y, pen_down=True)
        elif action == "end":
            await pipeline.enqueue_norm(x, y, pen_down=True)
            await pipeline.pen_up()
        return
    if kind == "clear":
        await pipeline.pen_up()
