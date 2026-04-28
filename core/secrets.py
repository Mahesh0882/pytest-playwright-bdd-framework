"""Secrets resolver with environment-variable precedence."""

from __future__ import annotations

import os
from typing import Any


def resolve_secret(config_value: str | None, env_var: str, required: bool = False) -> str:
    """Resolve secret value from env first, then config fallback."""
    env_value = os.getenv(env_var, "").strip()
    if env_value:
        return env_value
    if config_value:
        return str(config_value).strip()
    if required:
        raise ValueError(f"Missing required secret. Set environment variable: {env_var}")
    return ""


def mask_secret(value: str, visible_chars: int = 4) -> str:
    """Mask a secret for logging and diagnostics."""
    if not value:
        return ""
    if len(value) <= visible_chars:
        return "*" * len(value)
    return f"{value[:visible_chars]}{'*' * max(4, len(value) - visible_chars)}"


def merge_sensitive_config(base: dict[str, Any], updates: dict[str, Any]) -> dict[str, Any]:
    """Return merged config map with secret-aware overrides."""
    merged = dict(base)
    merged.update({k: v for k, v in updates.items() if v not in ("", None)})
    return merged
