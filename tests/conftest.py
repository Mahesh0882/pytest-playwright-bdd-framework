"""Global pytest and pytest-bdd hooks/fixtures."""

from __future__ import annotations

import json
from pathlib import Path
import hashlib
import hmac
import os
import zipfile
from typing import Generator

import allure
import pytest

from core.config import ConfigManager, RuntimeConfig
from core.constants import (
    ACCESSIBILITY_FILE,
    AUDIT_MANIFEST_FILE,
    EVIDENCE_BUNDLE_FILE,
    EVIDENCE_SIGNATURE_FILE,
    LOGS_DIR,
    OBSERVABILITY_FILE,
    RELIABILITY_FILE,
    RELIABILITY_HISTORY_FILE,
    REPORTS_DIR,
    SCREENSHOTS_DIR,
)
from core.accessibility import scan_accessibility
from core.logger import get_test_logger, setup_root_logger
from core.utils import sanitize_filename
from data.synthetic_factory import SyntheticDataFactory
from fixtures.api_fixture import api_client  # noqa: F401
from fixtures.auth_fixture import auth_admin, auth_readonly  # noqa: F401
from fixtures.browser import browser, browser_context, page, playwright_instance  # noqa: F401
from fixtures.hardware_fixture import device_client  # noqa: F401
from integrations.observability import export_run_metrics
from integrations.test_management import publish_test_management_summary


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption("--env", action="store", default="dev", help="Environment: dev/qa/prod")


@pytest.fixture(scope="session")
def runtime_config(pytestconfig: pytest.Config) -> RuntimeConfig:
    env = pytestconfig.getoption("--env")
    manager = ConfigManager(env=env)
    config = manager.get_runtime_config()
    pytestconfig._runtime_config = config  # type: ignore[attr-defined]
    return config


@pytest.fixture(scope="function")
def test_logger(request: pytest.FixtureRequest) -> Generator:
    setup_root_logger()
    node = sanitize_filename(request.node.nodeid)
    log_file = LOGS_DIR / f"{node}.json.log"
    logger = get_test_logger("test_logger", log_file)
    request.node._test_log_file = log_file  # type: ignore[attr-defined]
    yield logger


@pytest.fixture(scope="function")
def synthetic_data_factory(request: pytest.FixtureRequest) -> Generator[SyntheticDataFactory, None, None]:
    factory = SyntheticDataFactory()
    yield factory
    notes = factory.cleanup()
    request.config._synthetic_cleanup_notes = getattr(request.config, "_synthetic_cleanup_notes", []) + notes  # type: ignore[attr-defined]


@pytest.fixture(scope="function", autouse=True)
def accessibility_audit(request: pytest.FixtureRequest) -> Generator[None, None, None]:
    page_obj = _get_page_for_accessibility_audit(request)

    yield

    _record_accessibility_audit(request, page_obj)


def _accessibility_scan_enabled() -> bool:
    return os.getenv("ENABLE_A11Y_SCAN", "true").strip().lower() in {"1", "true", "yes", "y"}


def _get_page_for_accessibility_audit(request: pytest.FixtureRequest):  # type: ignore[no-untyped-def]
    if not _accessibility_scan_enabled() or "page" not in request.fixturenames:
        return None
    return request.getfixturevalue("page")


def _record_accessibility_audit(request: pytest.FixtureRequest, page_obj) -> None:  # type: ignore[no-untyped-def]
    if not page_obj:
        return
    if getattr(page_obj, "is_closed", lambda: False)():
        return
    result = scan_accessibility(page_obj)
    result["nodeid"] = request.node.nodeid
    a11y_results = getattr(request.config, "_a11y_results", [])
    a11y_results.append(result)
    request.config._a11y_results = a11y_results  # type: ignore[attr-defined]
    fail_on = os.getenv("A11Y_FAIL_ON_VIOLATIONS", "false").strip().lower() in {"1", "true", "yes", "y"}
    if fail_on and int(result.get("violation_count", 0)) > 0:
        raise AssertionError(
            f"Accessibility violations detected for {request.node.nodeid}: {result.get('violation_count')}"
        )


def pytest_bdd_before_scenario(request: pytest.FixtureRequest, feature, scenario) -> None:  # type: ignore[no-untyped-def]
    logger = request.getfixturevalue("test_logger")
    logger.info(
        "Starting scenario",
        extra={"feature": feature.name, "scenario": scenario.name},
    )


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo):  # type: ignore[no-untyped-def]
    outcome = yield
    report = outcome.get_result()
    if report.when != "call":
        return

    if report.failed and "page" in item.fixturenames:
        SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
        screenshot_path = SCREENSHOTS_DIR / f"{sanitize_filename(item.nodeid)}.png"
        page_obj = item.funcargs.get("page")
        if page_obj:
            page_obj.screenshot(path=str(screenshot_path), full_page=True)
            allure.attach.file(
                str(screenshot_path),
                name="failure-screenshot",
                attachment_type=allure.attachment_type.PNG,
            )

    log_file = getattr(item, "_test_log_file", None)
    if log_file and Path(log_file).exists():
        allure.attach.file(str(log_file), name="test-log", attachment_type=allure.attachment_type.JSON)

    if report.failed:
        payload = {"nodeid": item.nodeid, "phase": report.when, "longrepr": str(report.longrepr)}
        allure.attach(json.dumps(payload, indent=2), name="failure-debug", attachment_type=allure.attachment_type.JSON)
    if report.when == "call":
        reports = getattr(item.config, "_reliability_reports", [])
        reports.append(
            {
                "nodeid": item.nodeid,
                "outcome": report.outcome,
                "duration": report.duration,
                "failed": bool(report.failed),
            }
        )
        item.config._reliability_reports = reports


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(8192), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _create_signed_bundle(entries: list[dict[str, str | int]], signing_key: str) -> dict[str, str]:
    EVIDENCE_BUNDLE_FILE.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(EVIDENCE_BUNDLE_FILE, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
        for entry in entries:
            src = REPORTS_DIR / str(entry["path"])
            if src.exists():
                bundle.write(src, arcname=str(entry["path"]))
        if AUDIT_MANIFEST_FILE.exists():
            bundle.write(AUDIT_MANIFEST_FILE, arcname="audit/evidence_manifest.json")

    signature = hmac.new(
        signing_key.encode("utf-8"),
        EVIDENCE_BUNDLE_FILE.read_bytes(),
        hashlib.sha256,
    ).hexdigest()
    EVIDENCE_SIGNATURE_FILE.write_text(signature, encoding="utf-8")
    return {
        "bundle_file": EVIDENCE_BUNDLE_FILE.as_posix(),
        "signature_file": EVIDENCE_SIGNATURE_FILE.as_posix(),
        "hmac_sha256": signature,
    }


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:  # type: ignore[no-untyped-def]
    manifest_entries: list[dict[str, str | int]] = []
    for path in sorted(REPORTS_DIR.rglob("*")):
        if not path.is_file():
            continue
        if path == AUDIT_MANIFEST_FILE:
            continue
        relative = path.relative_to(REPORTS_DIR).as_posix()
        manifest_entries.append(
            {
                "path": relative,
                "sha256": _sha256_file(path),
                "size_bytes": path.stat().st_size,
            }
        )

    chain_seed = ""
    for entry in manifest_entries:
        chain_payload = f"{chain_seed}:{entry['path']}:{entry['sha256']}:{entry['size_bytes']}"
        chain_seed = hashlib.sha256(chain_payload.encode("utf-8")).hexdigest()

    AUDIT_MANIFEST_FILE.parent.mkdir(parents=True, exist_ok=True)
    reliability_reports = getattr(session.config, "_reliability_reports", [])
    total = len(reliability_reports)
    failed = sum(1 for r in reliability_reports if r.get("failed"))
    reliability = {
        "total_tests": total,
        "failed_tests": failed,
        "pass_rate_pct": round(((total - failed) / total) * 100, 2) if total else 0.0,
        "avg_duration_seconds": round(
            sum(float(r.get("duration", 0.0)) for r in reliability_reports) / total,
            3,
        )
        if total
        else 0.0,
    }
    RELIABILITY_FILE.parent.mkdir(parents=True, exist_ok=True)
    RELIABILITY_FILE.write_text(json.dumps(reliability, indent=2), encoding="utf-8")

    a11y_results = getattr(session.config, "_a11y_results", [])
    total_violations = sum(int(r.get("violation_count", 0)) for r in a11y_results)
    accessibility_summary = {
        "scanned_pages": len(a11y_results),
        "total_violations": total_violations,
        "results": a11y_results,
    }
    ACCESSIBILITY_FILE.parent.mkdir(parents=True, exist_ok=True)
    ACCESSIBILITY_FILE.write_text(json.dumps(accessibility_summary, indent=2), encoding="utf-8")

    history = []
    if RELIABILITY_HISTORY_FILE.exists():
        history = json.loads(RELIABILITY_HISTORY_FILE.read_text(encoding="utf-8"))
    history.append(reliability)
    RELIABILITY_HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    RELIABILITY_HISTORY_FILE.write_text(json.dumps(history[-100:], indent=2), encoding="utf-8")

    runtime_config = session.config._runtime_config if hasattr(session.config, "_runtime_config") else None
    signing_key = ""
    if runtime_config:
        signing_key = str(runtime_config.secrets.get("evidence_signing_key", "")).strip()
    signature_payload = (
        _create_signed_bundle(manifest_entries, signing_key=signing_key)
        if signing_key
        else {"bundle_file": "", "signature_file": "", "hmac_sha256": "", "note": "No signing key configured"}
    )
    management_result = (
        publish_test_management_summary(
            summary_path=REPORTS_DIR / "audit" / "test_management_payload.json",
            runtime_secrets=runtime_config.secrets if runtime_config else {},
            report_payload={"exitstatus": exitstatus, "reliability": reliability, "evidence_chain_hash": chain_seed},
        )
        if runtime_config
        else {"approved": False, "notes": ["No runtime config available"]}
    )
    observability_payload = {
        "exitstatus": exitstatus,
        "reliability": reliability,
        "accessibility": {
            "scanned_pages": accessibility_summary["scanned_pages"],
            "total_violations": accessibility_summary["total_violations"],
        },
        "synthetic_cleanup_notes": getattr(session.config, "_synthetic_cleanup_notes", []),
        "evidence_chain_hash": chain_seed,
    }
    observability_result = export_run_metrics(observability_payload, output_path=OBSERVABILITY_FILE)

    AUDIT_MANIFEST_FILE.write_text(
        json.dumps(
            {
                "exitstatus": exitstatus,
                "entries": manifest_entries,
                "evidence_chain_hash": chain_seed,
                "signed_bundle": signature_payload,
                "reliability": reliability,
                "accessibility": accessibility_summary,
                "observability_export": observability_result,
                "test_management_publish": management_result,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
