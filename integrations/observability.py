"""Observability export helpers for run metrics."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import requests


def export_run_metrics(metrics: dict[str, Any], output_path: Path) -> dict[str, Any]:
    """Write metrics locally and optionally post to webhook."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    webhook = os.getenv("OBSERVABILITY_WEBHOOK_URL", "").strip()
    result = {"file_exported": output_path.as_posix(), "webhook_published": False, "notes": []}
    if not webhook:
        result["notes"].append("Webhook export skipped: OBSERVABILITY_WEBHOOK_URL not set.")
        return result

    try:
        response = requests.post(webhook, json=metrics, timeout=15)
        result["webhook_published"] = response.status_code in {200, 201, 202}
        result["notes"].append(f"Webhook status={response.status_code}")
    except Exception as error:  # noqa: BLE001
        result["notes"].append(f"Webhook publish failed: {error}")
    return result
