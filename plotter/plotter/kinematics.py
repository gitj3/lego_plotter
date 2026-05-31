from __future__ import annotations

import math
from dataclasses import dataclass

from plotter.config import AppConfig, AxisConfig, CartesianConfig, TwoLinkConfig


@dataclass(frozen=True)
class PlotPoint:
    x_mm: float
    y_mm: float
    pen_down: bool


@dataclass(frozen=True)
class MotorTargets:
    """Motor positions in hub degrees (open-loop absolute)."""

    positions: dict[int, float]
    pen_down: bool


class KinematicsModel:
    def canvas_to_mm(self, x_norm: float, y_norm: float) -> tuple[float, float]:
        raise NotImplementedError

    def point_to_motors(self, point: PlotPoint) -> MotorTargets:
        raise NotImplementedError


def _axis_mm_to_deg(axis: AxisConfig, mm: float) -> float:
    sign = -1.0 if axis.invert else 1.0
    return sign * (mm / axis.mm_per_degree) + axis.offset_deg


class CartesianKinematics(KinematicsModel):
    """XY table / paper-feed plotter (Robot Inventor small plotter style)."""

    def __init__(self, cfg: AppConfig) -> None:
        self._ws = cfg.kinematics.workspace
        self._origin = cfg.kinematics.origin
        self._cart: CartesianConfig = cfg.kinematics.cartesian

    def canvas_to_mm(self, x_norm: float, y_norm: float) -> tuple[float, float]:
        x_norm = max(0.0, min(1.0, x_norm))
        y_norm = max(0.0, min(1.0, y_norm))
        x_mm = self._origin.x_mm + x_norm * self._ws.width_mm
        y_mm = self._origin.y_mm + (1.0 - y_norm) * self._ws.height_mm
        return x_mm, y_mm

    def point_to_motors(self, point: PlotPoint) -> MotorTargets:
        positions = {
            self._cart.x_port: _axis_mm_to_deg(self._cart.x, point.x_mm - self._origin.x_mm),
            self._cart.y_port: _axis_mm_to_deg(self._cart.y, point.y_mm - self._origin.y_mm),
        }
        pen_deg = self._cart.pen.down_deg if point.pen_down else self._cart.pen.up_deg
        positions[self._cart.pen_port] = pen_deg
        return MotorTargets(positions=positions, pen_down=point.pen_down)


class TwoLinkKinematics(KinematicsModel):
    """Planar 2-link arm inverse kinematics (elbow-up solution)."""

    def __init__(self, cfg: AppConfig) -> None:
        self._ws = cfg.kinematics.workspace
        self._origin = cfg.kinematics.origin
        self._arm: TwoLinkConfig = cfg.kinematics.two_link

    def canvas_to_mm(self, x_norm: float, y_norm: float) -> tuple[float, float]:
        x_norm = max(0.0, min(1.0, x_norm))
        y_norm = max(0.0, min(1.0, y_norm))
        x_mm = self._origin.x_mm + x_norm * self._ws.width_mm
        y_mm = self._origin.y_mm + (1.0 - y_norm) * self._ws.height_mm
        return x_mm, y_mm

    def _solve_ik(self, x_mm: float, y_mm: float) -> tuple[float, float]:
        l1 = self._arm.l1_mm
        l2 = self._arm.l2_mm
        dx = x_mm - self._arm.base_x_mm
        dy = y_mm - self._arm.base_y_mm
        dist_sq = dx * dx + dy * dy
        max_reach = l1 + l2 - 0.5
        min_reach = abs(l1 - l2) + 0.5
        dist = math.sqrt(dist_sq)
        if dist > max_reach:
            scale = max_reach / dist
            dx *= scale
            dy *= scale
            dist = max_reach
        elif dist < min_reach:
            scale = min_reach / max(dist, 1e-6)
            dx *= scale
            dy *= scale
            dist = min_reach

        cos_elbow = (dist * dist - l1 * l1 - l2 * l2) / (2.0 * l1 * l2)
        cos_elbow = max(-1.0, min(1.0, cos_elbow))
        elbow = math.acos(cos_elbow)

        k1 = (l1 * l1 + dist * dist - l2 * l2) / (2.0 * l1 * max(dist, 1e-6))
        k1 = max(-1.0, min(1.0, k1))
        shoulder = math.atan2(dy, dx) - math.acos(k1)

        elbow_sign = -1.0 if self._arm.elbow_invert else 1.0
        shoulder_deg = math.degrees(shoulder) + self._arm.shoulder_offset_deg
        elbow_deg = elbow_sign * math.degrees(elbow) + self._arm.elbow_offset_deg
        return shoulder_deg, elbow_deg

    def point_to_motors(self, point: PlotPoint) -> MotorTargets:
        shoulder_deg, elbow_deg = self._solve_ik(point.x_mm, point.y_mm)
        pen_deg = self._arm.pen.down_deg if point.pen_down else self._arm.pen.up_deg
        return MotorTargets(
            positions={
                self._arm.shoulder_port: shoulder_deg,
                self._arm.elbow_port: elbow_deg,
                self._arm.pen_port: pen_deg,
            },
            pen_down=point.pen_down,
        )


def build_kinematics(cfg: AppConfig) -> KinematicsModel:
    if cfg.kinematics.type == "two_link":
        return TwoLinkKinematics(cfg)
    return CartesianKinematics(cfg)
