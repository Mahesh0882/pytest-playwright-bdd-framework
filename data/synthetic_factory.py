"""Synthetic test data factory and cleanup registry."""

from __future__ import annotations

import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any


@dataclass
class SyntheticDataFactory:
    """Create synthetic entities and track cleanup callbacks."""

    created: list[dict[str, Any]] = field(default_factory=list)
    cleanup_callbacks: list[Callable[[], None]] = field(default_factory=list)

    def create_user(self, role: str = "standard") -> dict[str, Any]:
        token = uuid.uuid4().hex[:8]
        user = {
            "user_id": f"u-{token}",
            "username": f"test_{role}_{token}",
            "email": f"test_{token}@example.test",
            "role": role,
            "created_at": int(time.time()),
        }
        self.created.append({"entity": "user", "record": user})
        return user

    def create_post(self, user_id: str, title_prefix: str = "Synthetic") -> dict[str, Any]:
        token = uuid.uuid4().hex[:8]
        post = {
            "post_id": f"p-{token}",
            "title": f"{title_prefix} Post {token}",
            "body": f"Synthetic payload generated at {int(time.time())}",
            "userId": user_id,
        }
        self.created.append({"entity": "post", "record": post})
        return post

    def register_cleanup(self, callback: Callable[[], None]) -> None:
        self.cleanup_callbacks.append(callback)

    def cleanup(self) -> list[str]:
        notes: list[str] = []
        for callback in reversed(self.cleanup_callbacks):
            try:
                callback()
                notes.append("cleanup-ok")
            except Exception as error:  # noqa: BLE001
                notes.append(f"cleanup-error:{error}")
        self.cleanup_callbacks.clear()
        return notes
