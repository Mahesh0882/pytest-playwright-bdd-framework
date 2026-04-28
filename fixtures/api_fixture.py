"""API fixtures."""

from __future__ import annotations

import pytest

from api.api_client import APIClient
from core.config import RuntimeConfig


@pytest.fixture(scope="function")
def api_client(runtime_config: RuntimeConfig) -> APIClient:
    token = runtime_config.secrets.get("api_token")
    return APIClient(base_url=runtime_config.api["base_url"], token=token)
