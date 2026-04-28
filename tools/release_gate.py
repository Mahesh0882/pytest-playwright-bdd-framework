"""Release gate checks for CI quality enforcement."""

from __future__ import annotations

import json
import os
from pathlib import Path


def _read_json(path: Path) -> dict:
    if not path.exists():
        raise FileNotFoundError(f"Required gate input missing: {path.as_posix()}")
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    reliability = _read_json(Path("reports/audit/reliability_metrics.json"))
    accessibility = _read_json(Path("reports/audit/accessibility_report.json"))

    min_pass_rate = float(os.getenv("GATE_MIN_PASS_RATE_PCT", "95"))
    max_failed = int(os.getenv("GATE_MAX_FAILED_TESTS", "0"))
    max_a11y_violations = int(os.getenv("GATE_MAX_A11Y_VIOLATIONS", "20"))

    errors: list[str] = []
    pass_rate = float(reliability.get("pass_rate_pct", 0.0))
    failed_tests = int(reliability.get("failed_tests", 0))
    a11y_violations = int(accessibility.get("total_violations", 0))

    if pass_rate < min_pass_rate:
        errors.append(f"Pass rate gate failed: {pass_rate} < {min_pass_rate}")
    if failed_tests > max_failed:
        errors.append(f"Failed test gate failed: {failed_tests} > {max_failed}")
    if a11y_violations > max_a11y_violations:
        errors.append(f"A11y gate failed: {a11y_violations} > {max_a11y_violations}")

    if errors:
        print(json.dumps({"status": "failed", "errors": errors}, indent=2))
        return 1
    print(
        json.dumps(
            {
                "status": "passed",
                "pass_rate_pct": pass_rate,
                "failed_tests": failed_tests,
                "a11y_violations": a11y_violations,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
