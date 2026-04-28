"""Requests-based API client with retries, logging, and auth support."""

from __future__ import annotations

import logging
from typing import Any

import requests
from requests import Response

from core.constants import DEFAULT_API_TIMEOUT_SECS
from core.exceptions import APIClientError
from core.utils import retry


class APIClient:
    """Thin HTTP client wrapper for consistent behavior in tests."""

    def __init__(self, base_url: str, token: str | None = None) -> None:
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.logger = logging.getLogger(self.__class__.__name__)
        if token:
            self.session.headers.update({"Authorization": f"Bearer {token}"})
        self.session.headers.update({"Content-Type": "application/json"})

    @retry(attempts=3, delay_seconds=1.0, exceptions=(requests.RequestException,))
    def _request(self, method: str, path: str, **kwargs: Any) -> Response:
        if self.base_url.startswith("mock://"):
            return self._mock_request(method, path, **kwargs)

        url = f"{self.base_url}{path}"
        self.logger.info("API request %s %s", method, url)
        response = self.session.request(method, url, timeout=DEFAULT_API_TIMEOUT_SECS, **kwargs)
        self.logger.info("API response status=%s url=%s", response.status_code, url)
        return response

    def _mock_request(self, method: str, path: str, **kwargs: Any) -> Response:
        """Offline-safe mock API behavior for sandboxed/local runs."""
        response = Response()
        response.url = f"{self.base_url}{path}"
        response.encoding = "utf-8"

        if method.upper() == "GET" and path == "/posts":
            response.status_code = 200
            response._content = b'[{"id": 1, "title": "Mock Post", "body": "Sample body", "userId": 10}]'
            return response

        if method.upper() == "POST" and path == "/posts":
            payload = kwargs.get("json", {})
            created = {
                "id": 101,
                "title": payload.get("title", ""),
                "body": payload.get("body", ""),
                "userId": payload.get("userId", 0),
            }
            response.status_code = 201
            response._content = str(created).replace("'", '"').encode("utf-8")
            return response

        response.status_code = 404
        response._content = b'{"error":"Not found"}'
        return response

    def get(self, path: str, **kwargs: Any) -> Response:
        return self._request("GET", path, **kwargs)

    def post(self, path: str, json_payload: dict[str, Any], **kwargs: Any) -> Response:
        return self._request("POST", path, json=json_payload, **kwargs)

    @staticmethod
    def ensure_success(response: Response) -> None:
        if response.status_code >= 400:
            raise APIClientError(f"API call failed: {response.status_code} - {response.text}")
