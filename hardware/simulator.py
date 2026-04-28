"""Simple device simulator for TCP-like command/response behavior."""

from __future__ import annotations

from typing import Callable


class DeviceSimulator:
    """Mock device simulator with deterministic responses."""

    def __init__(self) -> None:
        self._responses: dict[str, str] = {
            "PING": "PONG",
            "STATUS": "OK",
            "RESET": "ACK",
        }

    def register_response(self, command: str, response: str) -> None:
        self._responses[command.upper()] = response

    def handle_command(self, command: str) -> str:
        normalized = command.strip().upper()
        return self._responses.get(normalized, "UNKNOWN_COMMAND")
