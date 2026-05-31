from __future__ import annotations

import asyncio
import logging
import math
from collections import deque

from plotter.config import AppConfig
from plotter.kinematics import PlotPoint, build_kinematics
from plotter.lwp3_hub import MindstormsHub

logger = logging.getLogger(__name__)


class StrokePipeline:
    """Buffers canvas strokes, maps to mm, and streams motor targets to the hub."""

    def __init__(self, cfg: AppConfig, hub: MindstormsHub) -> None:
        self._cfg = cfg
        self._hub = hub
        self._kin = build_kinematics(cfg)
        self._queue: asyncio.Queue[PlotPoint | None] = asyncio.Queue(maxsize=512)
        self._task: asyncio.Task | None = None
        self._last_sent: PlotPoint | None = None
        self._recent: deque[PlotPoint] = deque(maxlen=8)

    def start(self) -> None:
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._run())

    async def stop(self) -> None:
        if self._task and not self._task.done():
            await self._queue.put(None)
            await self._task
        self._task = None

    async def enqueue_norm(self, x_norm: float, y_norm: float, pen_down: bool) -> None:
        x_mm, y_mm = self._kin.canvas_to_mm(x_norm, y_norm)
        point = PlotPoint(x_mm=x_mm, y_mm=y_mm, pen_down=pen_down)
        if not self._should_send(point):
            return
        try:
            self._queue.put_nowait(point)
        except asyncio.QueueFull:
            logger.warning("Stroke queue full — dropping point")

    async def pen_up(self) -> None:
        if self._last_sent and self._last_sent.pen_down:
            up = PlotPoint(
                x_mm=self._last_sent.x_mm,
                y_mm=self._last_sent.y_mm,
                pen_down=False,
            )
            await self._queue.put(up)

    def _should_send(self, point: PlotPoint) -> bool:
        if self._last_sent is None:
            return True
        if point.pen_down != self._last_sent.pen_down:
            return True
        dx = point.x_mm - self._last_sent.x_mm
        dy = point.y_mm - self._last_sent.y_mm
        return math.hypot(dx, dy) >= self._cfg.motion.min_step_mm

    async def _run(self) -> None:
        interval = 1.0 / max(self._cfg.motion.send_rate_hz, 1.0)
        while True:
            point = await self._queue.get()
            if point is None:
                break
            targets = self._kin.point_to_motors(point)
            try:
                await self._hub.goto_motors(targets.positions, targets.pen_down)
            except Exception:
                logger.exception("Failed to send motor command")
            self._last_sent = point
            self._recent.append(point)
            await asyncio.sleep(interval)

    def snapshot(self) -> dict:
        last = self._last_sent
        return {
            "hub": self._hub.status_label,
            "queue_size": self._queue.qsize(),
            "last_mm": None
            if last is None
            else {"x": round(last.x_mm, 1), "y": round(last.y_mm, 1), "pen": last.pen_down},
        }
