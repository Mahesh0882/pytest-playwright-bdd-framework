"""Environment-aware YAML config management."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import yaml

from core.constants import DATA_DIR
from core.exceptions import ConfigError
from core.secrets import merge_sensitive_config, resolve_secret


@dataclass(frozen=True)
class RuntimeConfig:
    """Normalized runtime config object."""

    env: str
    ui: dict[str, Any]
    api: dict[str, Any]
    hardware: dict[str, Any]
    secrets: dict[str, Any]
    users: dict[str, Any]
    ui_sites: dict[str, Any]


class ConfigManager:
    """Loads static test data and environment-specific runtime config."""

    def __init__(self, env: str) -> None:
        self.env = env
        self._env_config = self._load_yaml(DATA_DIR / "env_config.yaml")
        self._test_data = self._load_yaml(DATA_DIR / "test_data.yaml")

    @staticmethod
    def _load_yaml(path: Any) -> dict[str, Any]:
        try:
            with open(path, "r", encoding="utf-8") as file:
                data = yaml.safe_load(file) or {}
                if not isinstance(data, dict):
                    raise ConfigError(f"YAML root must be object: {path}")
                return data
        except OSError as error:
            raise ConfigError(f"Failed to read config file: {path}") from error
        except yaml.YAMLError as error:
            raise ConfigError(f"Invalid YAML: {path}") from error

    def get_runtime_config(self) -> RuntimeConfig:
        env_settings = self._env_config.get("environments", {}).get(self.env)
        if not env_settings:
            raise ConfigError(f"Environment '{self.env}' not found in env_config.yaml")

        configured_secrets = env_settings.get("secrets", {})
        resolved_secrets = merge_sensitive_config(
            configured_secrets,
            {
                "api_token": resolve_secret(configured_secrets.get("api_token"), "API_TOKEN"),
                "jira_base_url": resolve_secret(configured_secrets.get("jira_base_url"), "JIRA_BASE_URL"),
                "jira_email": resolve_secret(configured_secrets.get("jira_email"), "JIRA_EMAIL"),
                "jira_api_token": resolve_secret(configured_secrets.get("jira_api_token"), "JIRA_API_TOKEN"),
                "zephyr_base_url": resolve_secret(configured_secrets.get("zephyr_base_url"), "ZEPHYR_BASE_URL"),
                "zephyr_api_token": resolve_secret(configured_secrets.get("zephyr_api_token"), "ZEPHYR_API_TOKEN"),
                "evidence_signing_key": resolve_secret(
                    configured_secrets.get("evidence_signing_key"),
                    "EVIDENCE_SIGNING_KEY",
                ),
            },
        )

        return RuntimeConfig(
            env=self.env,
            ui=env_settings.get("ui", {}),
            api=env_settings.get("api", {}),
            hardware=env_settings.get("hardware", {}),
            secrets=resolved_secrets,
            users=self._test_data.get("users", {}),
            ui_sites=self._test_data.get("ui_sites", {}),
        )
