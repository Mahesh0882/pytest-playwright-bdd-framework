"""Framework-wide constants."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
REPORTS_DIR = PROJECT_ROOT / "reports"
LOGS_DIR = REPORTS_DIR / "logs"
ARTIFACTS_DIR = REPORTS_DIR / "artifacts"
SCREENSHOTS_DIR = ARTIFACTS_DIR / "screenshots"
VIDEOS_DIR = ARTIFACTS_DIR / "videos"
TRACES_DIR = ARTIFACTS_DIR / "traces"
AUDIT_DIR = REPORTS_DIR / "audit"
AUDIT_MANIFEST_FILE = AUDIT_DIR / "evidence_manifest.json"
EVIDENCE_BUNDLE_FILE = AUDIT_DIR / "evidence_bundle.zip"
EVIDENCE_SIGNATURE_FILE = AUDIT_DIR / "evidence_bundle.sig"
RELIABILITY_FILE = AUDIT_DIR / "reliability_metrics.json"
RELIABILITY_HISTORY_FILE = DATA_DIR / "reliability_history.json"
ACCESSIBILITY_FILE = AUDIT_DIR / "accessibility_report.json"
OBSERVABILITY_FILE = AUDIT_DIR / "observability_run_metrics.json"

DEFAULT_TIMEOUT_MS = 10_000
DEFAULT_API_TIMEOUT_SECS = 30
