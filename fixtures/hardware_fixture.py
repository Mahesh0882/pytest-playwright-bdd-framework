"""Hardware fixtures."""

from __future__ import annotations

from typing import Generator

import pytest

from hardware.device_client import DeviceClient
from hardware.simulator import DeviceSimulator


@pytest.fixture(scope="function")
def device_client() -> Generator[DeviceClient, None, None]:
    simulator = DeviceSimulator()
    client = DeviceClient(simulator=simulator)
    client.connect()
    yield client
    client.disconnect()
