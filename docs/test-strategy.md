# Test Strategy

## Objectives

- Validate critical business workflows across UI, API, and hardware boundaries.
- Prevent regressions using risk-based suite selection.
- Provide auditable evidence for regulated delivery contexts.

## Test Pyramid and Scope

- API/contract tests: broad coverage, fastest feedback.
- Hardware integration tests: protocol and control validation using simulator-first model.
- UI BDD tests: critical user journeys and end-to-end confidence.
- Canvas/WebGL UI probes: deterministic checks for 3D interactions using canvas-targeted actions.
- Enterprise auth/UI contexts: frame, shadow DOM, and SSO-capable workflows are treated as first-class automation targets.

## Entry and Exit Criteria

- Entry:
  - target environment healthy
  - test data loaded
  - required credentials and secrets available
- Exit:
  - smoke suite passes for release candidate
  - no open critical defects
  - traceability matrix updated for new/changed requirements

## Risk-Based Suite Model

- `@smoke`: must pass in pull requests.
- `@regression`: full quality gate in nightly/release runs.
- `@hardware`: run with simulator and on real hardware schedule.
- AI-prioritized execution: run top risk-ranked tests first using `ai/test_prioritization.py` with 50% runtime budget targets.
- Defect detection safeguard: monitor top-slice detection rate and tune threshold to maintain near-full regression confidence.

## Defect and Flakiness Policy

- Failures triaged by root cause: product defect, test defect, environment issue.
- Flaky tests tagged `@flaky` and routed to quarantine workflow.
- Quarantined tests remain visible in reporting, excluded from blocking gates until fixed.
- Reliability telemetry captured per run (`reports/audit/reliability_metrics.json`) and trended in history.
- Release quality gates enforce pass-rate, failed-test, and accessibility budgets in CI.

## Evidence and Auditability

- Requirement IDs tagged in features (`@REQ-*`).
- Execution artifacts retained:
  - HTML and Allure reports
  - screenshots/videos/traces
  - structured per-test logs
- Traceability matrix maintained in `docs/traceability_matrix.csv`.
- AI optimization evidence can be exported from `ai/run_ai_optimization.py` JSON output for audit snapshots.
- Integrity manifest is generated at `reports/audit/evidence_manifest.json` with SHA-256 checksums and chain hash for tamper detection.
- Signed evidence bundle (`evidence_bundle.zip` + signature) is generated when `EVIDENCE_SIGNING_KEY` is configured.
- Accessibility scan report is generated at `reports/audit/accessibility_report.json`.
- Observability run metrics are exported to `reports/audit/observability_run_metrics.json` and can be forwarded to monitoring webhook.

## API Contract Governance

- Contract baselines are stored under `data/contracts/`.
- API tests enforce schema drift checks in `CONTRACT_MODE=check`.
- Controlled updates are allowed through `CONTRACT_MODE=update` after review.
