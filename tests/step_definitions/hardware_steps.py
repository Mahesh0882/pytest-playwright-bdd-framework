"""Step definitions for hardware scenarios."""

from __future__ import annotations

from pytest_bdd import given, parsers, then, when

from hardware.device_client import DeviceClient


@given("the simulated device is connected")
def ensure_device_connected(device_client: DeviceClient) -> None:
    assert device_client.connected is True


@when(parsers.parse('a "{command}" command is sent to the device'), target_fixture="device_response")
def send_command(device_client: DeviceClient, command: str) -> str:
    return device_client.send_command(command)


@then(parsers.parse('the device response should be "{expected}"'))
def assert_response(device_response: str, expected: str) -> None:
    assert device_response == expected
