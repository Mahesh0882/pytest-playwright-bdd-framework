"""Hardware device client abstraction (simulator-first, real-device-ready)."""

from __future__ import annotations

import logging

from core.exceptions import DeviceClientError
from hardware.simulator import DeviceSimulator


class DeviceClient:
    """Abstraction layer that can later swap simulator with real transport."""

    def __init__(self, simulator: DeviceSimulator) -> None:
        self.simulator = simulator
        self.logger = logging.getLogger(self.__class__.__name__)
        self.connected = False

    def connect(self) -> None:
        self.logger.info("Connecting to simulated device")
        self.connected = True

    def disconnect(self) -> None:
        self.logger.info("Disconnecting from simulated device")
        self.connected = False

    def send_command(self, command: str) -> str:
        if not self.connected:
            raise DeviceClientError("Device is not connected")
        self.logger.info("Sending device command: %s", command)
        response = self.simulator.handle_command(command)
        self.logger.info("Device response: %s", response)
        return response
