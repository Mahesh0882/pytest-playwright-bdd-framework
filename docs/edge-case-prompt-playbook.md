# Edge Case Prompt Playbook

This playbook contains reusable prompt patterns for requirement-based test generation.
It is based on common enterprise QA practices across finance, healthcare, SaaS, and regulated delivery programs.

## How to use

- Provide requirement text plus one prompt section below to the local LLM workflow.
- Keep generated output as first-pass draft.
- Always perform human QA review for completeness and regulatory alignment.

## Core Edge-Case Categories

1. Boundary values
2. Negative validation
3. State transitions and retries
4. Concurrency and race conditions
5. Timeout, latency, and degraded dependencies
6. Security and authorization
7. Data quality and malformed payloads
8. Localization and timezone
9. Accessibility and alternative input methods
10. Audit/traceability evidence checks

## Prompt Template: Boundary and Negative

Use this as user prompt suffix:

```
Generate additional edge-focused test cases that cover:
- minimum/maximum/exact-threshold boundary values
- off-by-one behavior around each threshold
- null/empty/whitespace-only inputs
- unsupported character sets and very long strings
- invalid enum values and missing required fields
Return strict JSON with explicit expected results.
```

## Prompt Template: API Reliability and Drift

```
Add API edge cases for:
- schema drift (new/missing field, type mismatch)
- timeout and retry behavior
- idempotency handling for repeated requests
- stale token, expired token, and wrong audience token
- partial dependency failure scenarios
For each test, include detection signal and rollback expectation.
```

## Prompt Template: Regulated Workflow (Medical/IVD style)

```
Generate tests that verify:
- requirement-to-test traceability IDs are present
- audit event generated for each critical action
- electronic record integrity and tamper detection behavior
- session timeout and re-authentication controls
- role segregation (admin, reviewer, readonly) for critical operations
- evidence artifact availability for failed and passed critical flows
Tag each case with risk priority p0/p1/p2.
```

## Prompt Template: UI Edge Cases (Complex DOM)

```
Generate robust UI test variants that account for:
- element inside iframe
- element inside shadow DOM
- dynamic text changes due to localization
- disabled-to-enabled transitions after async validation
- fallback locator strategies
Include precondition that selectors may be unstable and propose resilient assertion points.
```

## Review Checklist (Human-in-loop)

- Are all acceptance criteria covered?
- Did the model hallucinate endpoints, fields, or screens?
- Are negative and boundary cases sufficient?
- Are expected results testable and specific?
- Are security and authorization checks included?
- Are traceability and audit assertions present where needed?
