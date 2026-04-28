# AI Test Optimization Engine

## Overview

This framework includes an AI layer with two components:

1. **ML-based test prioritization** (`ai/test_prioritization.py`)
2. **NLP-based defect log classification** (`ai/log_classifier.py`)
3. **Optional local-LLM test generation + rubric scoring** (`ai/llm_testcase_assistant.py`)
4. **Optional local-LLM defect summarization + duplicate clustering**
5. **Optional local-LLM Jira-ready failure narrative generation**

The objective is to reduce runtime while preserving defect detection effectiveness.

## 1) ML-Based Test Prioritization

The prioritization engine uses Scikit-learn (`RandomForestClassifier`) to estimate test failure probability using:

- historical failure behavior
- duration and flakiness trends
- code-change impact signals
- domain and criticality metadata

### Input data columns

- `test_id`, `nodeid`
- `domain`, `priority_tier`, `last_outcome`, `change_touched`
- `failure_rate_30d`, `failure_count_90d`
- `avg_duration_seconds`
- `change_overlap_score`, `lines_changed`
- `recent_defect_density`, `flaky_index`, `days_since_last_failure`
- `failed_next_run` (target label)

### Output

- Ranked tests with `failure_probability`
- Runtime-budget selection (`runtime_budget_fraction=0.50` by default)
- Auto-tuned ranking strategy (`alpha`) to maximize detection under runtime budget
- Metrics including:
  - AUC / precision / recall / F1
  - runtime reduction %
  - defect detection rate %

## 2) NLP Defect Log Classification

The log classifier uses TF-IDF + Logistic Regression to classify defect reports into triage buckets.

Default labels:

- `ui-defect`
- `api-defect`
- `hardware-defect`
- `environment`
- `test-data`

### Output

- classification accuracy and weighted F1
- full class-wise report
- triage effort reduction estimate

## Sample Datasets

The project includes ready-to-run datasets in `data/ml`:

- `test_execution_history.csv` (1,000 records)
- `current_suite_snapshot.csv` (200 records)
- `defect_reports.csv` (1,200 records)

## Run Commands

Run prioritization:

```bash
python -m ai.run_ai_optimization prioritize
```

Run NLP log classification:

```bash
python -m ai.run_ai_optimization classify-logs
```

Run local-LLM assistant:

```bash
python -m ai.run_ai_optimization local-llm-assist --requirements-file data/ml/sample_requirement_spec.txt --output-file reports/llm-testcase-assist.json
```

Run local-LLM defect intelligence:

```bash
python -m ai.run_ai_optimization local-llm-defect-intel --dataset-file data/ml/defect_reports.csv --output-file reports/llm-defect-intel.json
```

Run local-LLM Jira narrative:

```bash
python -m ai.run_ai_optimization local-llm-jira-narrative --failure-context-file data/ml/sample_failure_context.json --output-file reports/llm-jira-narrative.json
```

Generate combined report JSON:

```bash
python -m ai.run_ai_optimization full-summary --output-file reports/ai-optimization-summary.json
```

Run pytest with ML-prioritized subset:

```bash
python tests/test_runner.py --env qa --browser chromium --use-ml-prioritization --runtime-budget-fraction 0.5
```

## AI-Assisted Test Case Evaluation Rubric

For AI-generated tests, the framework can be evaluated using a six-dimension rubric:

1. Instruction Following
2. Truthfulness
3. Correctness
4. Verbosity
5. Writing Quality
6. Overall Quality

This helps flag hallucinated scenarios and low-quality generated tests before they enter regulated validation workflows.

### Local LLM setup

- Default local endpoint: `http://localhost:11434` (Ollama-compatible)
- Default model: `qwen2.5:7b-instruct`
- Override using env vars:
  - `LOCAL_LLM_BASE_URL`
  - `LOCAL_LLM_MODEL`

### System prompts

Prompts are embedded in `ai/llm_testcase_assistant.py`:

- `TESTCASE_SYSTEM_PROMPT`: generates strict JSON test cases from requirement text
- `RUBRIC_SYSTEM_PROMPT`: scores generated tests across six rubric dimensions and surfaces hallucination risk
- `DEFECT_SUMMARY_SYSTEM_PROMPT`: summarizes defect clusters and probable causes
- `JIRA_NARRATIVE_SYSTEM_PROMPT`: generates Jira-ready failure narratives

Edge-case prompt playbook:

- `docs/edge-case-prompt-playbook.md`
