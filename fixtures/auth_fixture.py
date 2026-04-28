"""Authentication fixtures for role-based testing patterns."""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from core.config import RuntimeConfig


@dataclass(frozen=True)
class AuthContext:
    """Represents authenticated user context for tests."""

    username: str
    role: str
    token: str


def _build_auth_context(user: dict, role: str) -> AuthContext:
    token_seed = f"{user['username']}:{role}"
    return AuthContext(username=user["username"], role=role, token=f"token::{token_seed}")


@pytest.fixture(scope="function")
def auth_admin(runtime_config: RuntimeConfig) -> AuthContext:
    user = runtime_config.users.get("admin_user", runtime_config.users["valid_user"])
    return _build_auth_context(user, role="admin")


@pytest.fixture(scope="function")
def auth_readonly(runtime_config: RuntimeConfig) -> AuthContext:
    user = runtime_config.users.get("readonly_user", runtime_config.users["valid_user"])
    return _build_auth_context(user, role="readonly")
