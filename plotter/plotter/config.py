from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

DEFAULT_CONFIG = Path(__file__).resolve().parent.parent / "config.yaml"


@dataclass
class AxisConfig:
    mm_per_degree: float = 0.35
    offset_deg: float = 0.0
    invert: bool = False


@dataclass
class PenConfig:
    up_deg: float = 0.0
    down_deg: float = 55.0


@dataclass
class CartesianConfig:
    x_port: int = 0
    y_port: int = 1
    pen_port: int = 2
    x: AxisConfig = field(default_factory=AxisConfig)
    y: AxisConfig = field(default_factory=lambda: AxisConfig(mm_per_degree=0.25, invert=True))
    pen: PenConfig = field(default_factory=PenConfig)


@dataclass
class TwoLinkConfig:
    l1_mm: float = 80.0
    l2_mm: float = 80.0
    base_x_mm: float = 90.0
    base_y_mm: float = 0.0
    shoulder_port: int = 0
    elbow_port: int = 1
    pen_port: int = 2
    shoulder_offset_deg: float = 0.0
    elbow_offset_deg: float = 0.0
    elbow_invert: bool = False
    pen: PenConfig = field(default_factory=PenConfig)


@dataclass
class WorkspaceConfig:
    width_mm: float = 180.0
    height_mm: float = 120.0


@dataclass
class CanvasConfig:
    width_px: int = 800
    height_px: int = 600


@dataclass
class OriginConfig:
    x_mm: float = 0.0
    y_mm: float = 0.0


@dataclass
class KinematicsConfig:
    type: str = "cartesian"
    workspace: WorkspaceConfig = field(default_factory=WorkspaceConfig)
    canvas: CanvasConfig = field(default_factory=CanvasConfig)
    origin: OriginConfig = field(default_factory=OriginConfig)
    cartesian: CartesianConfig = field(default_factory=CartesianConfig)
    two_link: TwoLinkConfig = field(default_factory=TwoLinkConfig)


@dataclass
class HubConfig:
    name: str | None = None
    simulate: bool = True
    connect_timeout_s: float = 15.0


@dataclass
class MotionConfig:
    speed: int = 75
    max_power: int = 100
    end_state: str = "hold"
    min_step_mm: float = 0.8
    send_rate_hz: float = 12.0


@dataclass
class ServerConfig:
    host: str = "0.0.0.0"
    port: int = 8765


@dataclass
class AppConfig:
    hub: HubConfig = field(default_factory=HubConfig)
    kinematics: KinematicsConfig = field(default_factory=KinematicsConfig)
    motion: MotionConfig = field(default_factory=MotionConfig)
    server: ServerConfig = field(default_factory=ServerConfig)


def _axis(data: dict[str, Any] | None) -> AxisConfig:
    data = data or {}
    return AxisConfig(
        mm_per_degree=float(data.get("mm_per_degree", 0.35)),
        offset_deg=float(data.get("offset_deg", 0)),
        invert=bool(data.get("invert", False)),
    )


def _pen(data: dict[str, Any] | None) -> PenConfig:
    data = data or {}
    return PenConfig(
        up_deg=float(data.get("up_deg", 0)),
        down_deg=float(data.get("down_deg", 55)),
    )


def load_config(path: Path | str | None = None) -> AppConfig:
    path = Path(path or DEFAULT_CONFIG)
    with path.open(encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}

    hub_raw = raw.get("hub", {})
    kin_raw = raw.get("kinematics", {})
    cart_raw = kin_raw.get("cartesian", {})
    two_raw = kin_raw.get("two_link", {})
    ws_raw = kin_raw.get("workspace", {})
    canvas_raw = kin_raw.get("canvas", {})
    origin_raw = kin_raw.get("origin", {})
    motion_raw = raw.get("motion", {})
    server_raw = raw.get("server", {})

    return AppConfig(
        hub=HubConfig(
            name=hub_raw.get("name"),
            simulate=bool(hub_raw.get("simulate", True)),
            connect_timeout_s=float(hub_raw.get("connect_timeout_s", 15)),
        ),
        kinematics=KinematicsConfig(
            type=str(kin_raw.get("type", "cartesian")),
            workspace=WorkspaceConfig(
                width_mm=float(ws_raw.get("width_mm", 180)),
                height_mm=float(ws_raw.get("height_mm", 120)),
            ),
            canvas=CanvasConfig(
                width_px=int(canvas_raw.get("width_px", 800)),
                height_px=int(canvas_raw.get("height_px", 600)),
            ),
            origin=OriginConfig(
                x_mm=float(origin_raw.get("x_mm", 0)),
                y_mm=float(origin_raw.get("y_mm", 0)),
            ),
            cartesian=CartesianConfig(
                x_port=int(cart_raw.get("x_port", 0)),
                y_port=int(cart_raw.get("y_port", 1)),
                pen_port=int(cart_raw.get("pen_port", 2)),
                x=_axis(cart_raw.get("x")),
                y=_axis(cart_raw.get("y")),
                pen=_pen(cart_raw.get("pen")),
            ),
            two_link=TwoLinkConfig(
                l1_mm=float(two_raw.get("l1_mm", 80)),
                l2_mm=float(two_raw.get("l2_mm", 80)),
                base_x_mm=float(two_raw.get("base_x_mm", 90)),
                base_y_mm=float(two_raw.get("base_y_mm", 0)),
                shoulder_port=int(two_raw.get("shoulder_port", 0)),
                elbow_port=int(two_raw.get("elbow_port", 1)),
                pen_port=int(two_raw.get("pen_port", 2)),
                shoulder_offset_deg=float(two_raw.get("shoulder_offset_deg", 0)),
                elbow_offset_deg=float(two_raw.get("elbow_offset_deg", 0)),
                elbow_invert=bool(two_raw.get("elbow_invert", False)),
                pen=_pen(two_raw.get("pen")),
            ),
        ),
        motion=MotionConfig(
            speed=int(motion_raw.get("speed", 75)),
            max_power=int(motion_raw.get("max_power", 100)),
            end_state=str(motion_raw.get("end_state", "hold")),
            min_step_mm=float(motion_raw.get("min_step_mm", 0.8)),
            send_rate_hz=float(motion_raw.get("send_rate_hz", 12)),
        ),
        server=ServerConfig(
            host=str(server_raw.get("host", "0.0.0.0")),
            port=int(server_raw.get("port", 8765)),
        ),
    )
