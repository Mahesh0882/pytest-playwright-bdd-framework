PYTHON ?= python
AI_MODULE = ai.run_ai_optimization
AI_REPORT = reports/ai-optimization-summary.json
PYTEST ?= $(PYTHON) -m pytest
ENV ?= dev
BROWSER ?= chromium

.PHONY: ai-prioritize ai-classify ai-summary ai-llm-assist ai-llm-defect-intel ai-llm-jira-narrative ai-llm-release-notes governance-check

ai-prioritize:
	$(PYTHON) -m $(AI_MODULE) prioritize

ai-classify:
	$(PYTHON) -m $(AI_MODULE) classify-logs

ai-summary:
	$(PYTHON) -m $(AI_MODULE) full-summary --output-file $(AI_REPORT)

ai-llm-assist:
	$(PYTHON) -m $(AI_MODULE) local-llm-assist --requirements-file data/ml/sample_requirement_spec.txt --output-file reports/llm-testcase-assist.json

ai-llm-defect-intel:
	$(PYTHON) -m $(AI_MODULE) local-llm-defect-intel --dataset-file data/ml/defect_reports.csv --output-file reports/llm-defect-intel.json

ai-llm-jira-narrative:
	$(PYTHON) -m $(AI_MODULE) local-llm-jira-narrative --failure-context-file data/ml/sample_failure_context.json --output-file reports/llm-jira-narrative.json

ai-llm-release-notes:
	$(PYTHON) -m $(AI_MODULE) local-llm-release-notes --ai-summary-file reports/ai-optimization-summary.json --defect-intel-file reports/llm-defect-intel.json --jira-narrative-file reports/llm-jira-narrative.json --output-file reports/llm-release-intelligence.json

governance-check:
	CONTRACT_MODE=check $(PYTEST) tests/test_api_bdd.py --env=$(ENV) --browser=$(BROWSER) -q
	$(PYTHON) -m $(AI_MODULE) full-summary --output-file $(AI_REPORT)
	PUBLISH_TEST_MGMT=false $(PYTEST) --env=$(ENV) --browser=$(BROWSER) -m "not flaky" -q
