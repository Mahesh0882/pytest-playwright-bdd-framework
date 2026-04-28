"""Approval-gated Jira/Zephyr publishing integration."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import requests

from core.secrets import mask_secret


def _is_approved() -> bool:
    return os.getenv("PUBLISH_TEST_MGMT", "false").strip().lower() in {"1", "true", "yes", "y"}


def publish_test_management_summary(
    summary_path: Path,
    runtime_secrets: dict[str, Any],
    report_payload: dict[str, Any],
) -> dict[str, Any]:
    """
    Publish summary to Jira/Zephyr only when explicitly approved.

    This function is safe by default; no external publishing unless `PUBLISH_TEST_MGMT=true`.
    """
    approved = _is_approved()
    approved_by = os.getenv("PUBLISH_APPROVED_BY", "").strip()
    result: dict[str, Any] = {
        "approved": approved,
        "approved_by": approved_by,
        "jira_published": False,
        "zephyr_published": False,
        "notes": [],
    }
    if not approved:
        result["notes"].append("Publishing skipped: PUBLISH_TEST_MGMT is not enabled.")
        return result
    if not approved_by:
        result["notes"].append("Publishing skipped: PUBLISH_APPROVED_BY is required for manual approval trail.")
        return result

    payload_text = json.dumps(report_payload, indent=2)
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(payload_text, encoding="utf-8")
    result["notes"].append(f"Prepared payload at {summary_path.as_posix()}")

    jira_url = runtime_secrets.get("jira_base_url", "").rstrip("/")
    jira_email = runtime_secrets.get("jira_email", "")
    jira_token = runtime_secrets.get("jira_api_token", "")
    jira_issue = os.getenv("JIRA_ISSUE_KEY", "").strip()
    if jira_url and jira_email and jira_token and jira_issue:
        url = f"{jira_url}/rest/api/3/issue/{jira_issue}/comment"
        body = {"body": f"Automation summary approved by {approved_by}\n\n{payload_text}"}
        response = requests.post(url, json=body, auth=(jira_email, jira_token), timeout=20)
        result["jira_published"] = response.status_code in {200, 201}
        result["notes"].append(
            f"Jira publish status={response.status_code} issue={jira_issue} auth={mask_secret(jira_email)}"
        )
    else:
        result["notes"].append("Jira publish skipped: missing Jira URL/email/token/issue key.")

    zephyr_url = runtime_secrets.get("zephyr_base_url", "").rstrip("/")
    zephyr_token = runtime_secrets.get("zephyr_api_token", "")
    zephyr_cycle = os.getenv("ZEPHYR_CYCLE_KEY", "").strip()
    if zephyr_url and zephyr_token and zephyr_cycle:
        url = f"{zephyr_url}/automation/results"
        body = {
            "approved_by": approved_by,
            "cycle_key": zephyr_cycle,
            "summary": report_payload,
        }
        headers = {"Authorization": f"Bearer {zephyr_token}", "Content-Type": "application/json"}
        response = requests.post(url, json=body, headers=headers, timeout=20)
        result["zephyr_published"] = response.status_code in {200, 201, 202}
        result["notes"].append(f"Zephyr publish status={response.status_code} cycle={zephyr_cycle}")
    else:
        result["notes"].append("Zephyr publish skipped: missing Zephyr URL/token/cycle key.")

    return result
