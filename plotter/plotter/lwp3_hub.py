from __future__ import annotations

import asyncio
import logging
import struct

from bleak import BleakClient, BleakScanner
from bleak.backends.device import BLEDevice
from bleak.backends.scanner import AdvertisementData

from pybricksdev.ble.lwp3 import (
    LEGO_CID,
    LWP3_HUB_CHARACTERISTIC_UUID,
    LWP3_HUB_SERVICE_UUID,
)
from pybricksdev.ble.lwp3.bytecodes import EndInfo, HubKind, PortOutputCommand, StartInfo
from pybricksdev.ble.lwp3.messages import HwNetCmdRequestConnectionMessage, parse_message

from plotter.config import AppConfig, MotionConfig

logger = logging.getLogger(__name__)

_END_STATE = {"float": 0, "hold": 126, "brake": 127}


class HubState:
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    SIMULATED = "simulated"


def _build_goto_abs(port: int, abs_deg: int, motion: MotionConfig) -> bytes:
    """LWP3 Port Output Command — GotoAbsolutePosition (sub-command 0x0D)."""
    end_state = _END_STATE.get(motion.end_state, 126)
    payload = struct.pack(
        "<BBBiBBBB",
        port,
        StartInfo.IMMEDIATE | EndInfo.NO_ACTION,
        PortOutputCommand.GOTO_ABS_POS,
        int(abs_deg),
        motion.speed,
        motion.max_power,
        end_state,
        0,
    )
    length = 3 + len(payload)
    return bytes([length, 0, 0x81]) + payload


class MindstormsHub:
    """Open-loop motor control over LEGO Wireless Protocol v3 (51515 / SPIKE Prime)."""

    def __init__(self, cfg: AppConfig) -> None:
        self._cfg = cfg
        self._client: BleakClient | None = None
        self._lock = asyncio.Lock()
        self.state = HubState.SIMULATED if cfg.hub.simulate else HubState.DISCONNECTED
        self._last_pen_down: bool | None = None
        self._motor_positions: dict[int, float] = {}

    @property
    def status_label(self) -> str:
        return self.state

    def _match_hub(self, device: BLEDevice, adv: AdvertisementData) -> bool:
        if LWP3_HUB_SERVICE_UUID.lower() not in adv.service_uuids:
            return False
        mfg = adv.manufacturer_data.get(LEGO_CID)
        if not mfg or len(mfg) < 2:
            return False
        if HubKind(mfg[1]) != HubKind.TECHNIC_LARGE:
            return False
        if self._cfg.hub.name and device.name != self._cfg.hub.name:
            return False
        return True

    async def connect(self) -> None:
        if self._cfg.hub.simulate:
            self.state = HubState.SIMULATED
            logger.info("Hub simulation mode — motor commands are logged only")
            return

        self.state = HubState.CONNECTING
        device = await BleakScanner.find_device_by_filter(
            self._match_hub,
            timeout=self._cfg.hub.connect_timeout_s,
        )
        if device is None:
            self.state = HubState.DISCONNECTED
            raise RuntimeError(
                "No Robot Inventor / SPIKE Prime hub found. "
                "Turn the hub on, quit the LEGO app, and press the hub button if prompted."
            )

        self._client = BleakClient(device)

        def on_disconnect(_client: BleakClient) -> None:
            logger.warning("Hub disconnected")
            self.state = HubState.DISCONNECTED
            self._client = None

        await self._client.connect(disconnected_callback=on_disconnect)
        await asyncio.sleep(0.5)

        def on_notify(_handle: int, data: bytearray) -> None:
            try:
                msg = parse_message(bytes(data))
                logger.debug("hub: %s", msg)
            except Exception:
                logger.debug("hub raw: %s", data.hex())

        await self._client.start_notify(LWP3_HUB_CHARACTERISTIC_UUID, on_notify)
        await self._client.write_gatt_char(
            LWP3_HUB_CHARACTERISTIC_UUID,
            bytes(HwNetCmdRequestConnectionMessage(button_pressed=False)),
            response=True,
        )
        await asyncio.sleep(0.3)
        self.state = HubState.CONNECTED
        logger.info("Connected to hub %s", device.name or device.address)

    async def disconnect(self) -> None:
        if self._client and self._client.is_connected:
            await self._client.disconnect()
        self._client = None
        if not self._cfg.hub.simulate:
            self.state = HubState.DISCONNECTED

    async def _write(self, payload: bytes) -> None:
        if self.state == HubState.SIMULATED:
            logger.debug("sim motor cmd: %s", payload.hex())
            return
        if not self._client or not self._client.is_connected:
            raise RuntimeError("Hub not connected")
        await self._client.write_gatt_char(
            LWP3_HUB_CHARACTERISTIC_UUID,
            payload,
            response=True,
        )

    async def goto_motors(self, positions: dict[int, float], pen_down: bool) -> None:
        async with self._lock:
            motion = self._cfg.motion
            for port, deg in sorted(positions.items()):
                if self._motor_positions.get(port) == deg:
                    continue
                msg = _build_goto_abs(port, int(round(deg)), motion)
                await self._write(msg)
                self._motor_positions[port] = deg
            if self._last_pen_down != pen_down:
                self._last_pen_down = pen_down
