"""Local LLM client for offline/air-gapped workflows."""

from __future__ import annotations

import os
from typing import Any

import requests


class LocalLLMClient:
    """Client for local model servers such as Ollama."""

    def __init__(self, model: str | None = None, base_url: str | None = None, timeout_seconds: int = 120) -> None:
        self.model = model or os.getenv("LOCAL_LLM_MODEL", "qwen2.5:7b-instruct")
        self.base_url = base_url or os.getenv("LOCAL_LLM_BASE_URL", "http://localhost:11434")
        self.timeout_seconds = timeout_seconds

    def generate(self, system_prompt: str, user_prompt: str, temperature: float = 0.2) -> str:
        url = f"{self.base_url.rstrip('/')}/api/generate"
        payload: dict[str, Any] = {
            "model": self.model,
            "system": system_prompt,
            "prompt": user_prompt,
            "stream": False,
            "options": {"temperature": temperature},
        }
        response = requests.post(url, json=payload, timeout=self.timeout_seconds)
        response.raise_for_status()
        body = response.json()
        return str(body.get("response", "")).strip()
