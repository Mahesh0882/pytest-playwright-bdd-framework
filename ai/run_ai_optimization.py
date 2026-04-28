"""CLI entrypoint for AI-based test optimization workflows."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from ai.llm_testcase_assistant import (
    generate_and_score,
    generate_jira_failure_narrative,
    generate_release_intelligence_brief,
    load_defect_rows_from_csv,
    summarize_and_cluster_defects,
)
from ai.log_classifier import DefectLogClassifier
from ai.local_llm import LocalLLMClient
from ai.test_prioritization import TestPrioritizationEngine


def _write_json_if_requested(payload: dict[str, Any], output_file: str | None) -> None:
    if not output_file:
        return
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def build_prioritization_payload(args: argparse.Namespace) -> dict[str, Any]:
    engine = TestPrioritizationEngine()
    train_data = engine.load_dataset(args.history_file)
    current_data = engine.load_dataset(args.current_suite_file)

    engine.train(train_data)
    plan = engine.build_optimized_plan(
        eval_data=current_data,
        runtime_budget_fraction=args.runtime_budget_fraction,
        target_detection_rate_pct=args.target_detection_rate_pct,
    )
    metrics = engine.evaluate(current_data, runtime_budget_fraction=args.runtime_budget_fraction)
    ranked = engine.rank_tests(current_data)
    output: dict[str, Any] = {
        "evaluation": engine.summarize_metrics(metrics, plan=plan),
        "runtime_budget_fraction": args.runtime_budget_fraction,
        "selected_tests_count": len(plan.selected_nodeids),
        "selected_nodeids": plan.selected_nodeids,
        "top_ranked": ranked.head(args.top_n).to_dict(orient="records"),
    }
    return output


def run_prioritization(args: argparse.Namespace) -> int:
    output = build_prioritization_payload(args)
    print(json.dumps(output, indent=2))
    _write_json_if_requested(output, args.output_file)
    return 0


def build_log_analysis_payload(args: argparse.Namespace) -> dict[str, Any]:
    classifier = DefectLogClassifier()
    dataset = classifier.load_dataset(args.dataset_file)
    metrics, report = classifier.evaluate(dataset)
    triage = classifier.estimate_triage_effort_reduction(total_defects=len(dataset))

    output: dict[str, Any] = {
        "accuracy": round(metrics.accuracy, 3),
        "weighted_f1": round(metrics.weighted_f1, 3),
        "records_classified": metrics.records_classified,
        "triage_effort": triage,
        "classification_report": report,
    }
    return output


def run_log_analysis(args: argparse.Namespace) -> int:
    output = build_log_analysis_payload(args)
    print(json.dumps(output, indent=2))
    _write_json_if_requested(output, args.output_file)
    return 0


def run_full_summary(args: argparse.Namespace) -> int:
    prioritize_payload = build_prioritization_payload(args)
    logs_payload = build_log_analysis_payload(args)
    summary = {
        "project": "AI Test Optimization Engine",
        "targets": {
            "runtime_reduction_pct": 50.0,
            "defect_detection_rate_pct": args.target_detection_rate_pct,
            "log_classification_accuracy_pct": args.log_accuracy_target_pct,
            "triage_effort_reduction_pct": 60.0,
        },
        "prioritization": prioritize_payload,
        "defect_log_classification": logs_payload,
    }
    print(json.dumps(summary, indent=2))
    _write_json_if_requested(summary, args.output_file)
    return 0


def run_local_llm_assist(args: argparse.Namespace) -> int:
    requirements_path = Path(args.requirements_file)
    requirement_text = requirements_path.read_text(encoding="utf-8")
    client = LocalLLMClient(model=args.model, base_url=args.base_url, timeout_seconds=args.timeout_seconds)
    result = generate_and_score(requirement_text=requirement_text, client=client)
    payload = {
        "model": result.model,
        "requirements_file": requirements_path.as_posix(),
        "requirement_excerpt": result.requirement_excerpt,
        "generated_test_cases_count": len(result.test_cases),
        "generated_test_cases": result.test_cases,
        "rubric_scores": result.rubric_scores,
        "issues": result.issues,
        "hallucination_risks": result.hallucination_risks,
        "recommendations": result.recommendations,
        "system_prompts": {
            "generation": "ai.llm_testcase_assistant.TESTCASE_SYSTEM_PROMPT",
            "rubric": "ai.llm_testcase_assistant.RUBRIC_SYSTEM_PROMPT",
        },
    }
    print(json.dumps(payload, indent=2))
    _write_json_if_requested(payload, args.output_file)
    return 0


def run_local_llm_defect_intel(args: argparse.Namespace) -> int:
    client = LocalLLMClient(model=args.model, base_url=args.base_url, timeout_seconds=args.timeout_seconds)
    rows = load_defect_rows_from_csv(args.dataset_file, limit=args.limit)
    result = summarize_and_cluster_defects(
        defect_rows=rows,
        client=client,
        similarity_threshold=args.similarity_threshold,
    )
    payload = {
        "model": result.model,
        "dataset_file": args.dataset_file,
        "total_reports": result.total_reports,
        "clusters": result.clusters,
        "cluster_summaries": result.cluster_summaries,
        "system_prompt": "ai.llm_testcase_assistant.DEFECT_SUMMARY_SYSTEM_PROMPT",
    }
    print(json.dumps(payload, indent=2))
    _write_json_if_requested(payload, args.output_file)
    return 0


def run_local_llm_jira_narrative(args: argparse.Namespace) -> int:
    client = LocalLLMClient(model=args.model, base_url=args.base_url, timeout_seconds=args.timeout_seconds)
    context_path = Path(args.failure_context_file)
    context = json.loads(context_path.read_text(encoding="utf-8"))
    narrative = generate_jira_failure_narrative(failure_context=context, client=client)
    payload = {
        "model": client.model,
        "failure_context_file": context_path.as_posix(),
        "jira_narrative": narrative,
        "system_prompt": "ai.llm_testcase_assistant.JIRA_NARRATIVE_SYSTEM_PROMPT",
    }
    print(json.dumps(payload, indent=2))
    _write_json_if_requested(payload, args.output_file)
    return 0


def _read_json_or_empty(path: str) -> dict[str, Any]:
    target = Path(path)
    if not target.exists():
        return {}
    return json.loads(target.read_text(encoding="utf-8"))


def run_local_llm_release_notes(args: argparse.Namespace) -> int:
    client = LocalLLMClient(model=args.model, base_url=args.base_url, timeout_seconds=args.timeout_seconds)
    ai_summary = _read_json_or_empty(args.ai_summary_file)
    defect_intel = _read_json_or_empty(args.defect_intel_file)
    jira_narrative = _read_json_or_empty(args.jira_narrative_file)
    brief = generate_release_intelligence_brief(
        ai_summary=ai_summary,
        defect_intel=defect_intel,
        jira_narrative=jira_narrative,
        client=client,
    )
    payload = {
        "model": client.model,
        "inputs": {
            "ai_summary_file": args.ai_summary_file,
            "defect_intel_file": args.defect_intel_file,
            "jira_narrative_file": args.jira_narrative_file,
        },
        "release_intelligence_brief": brief,
        "system_prompt": "ai.llm_testcase_assistant.RELEASE_BRIEF_SYSTEM_PROMPT",
    }
    print(json.dumps(payload, indent=2))
    _write_json_if_requested(payload, args.output_file)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="AI Test Optimization Engine")
    subparsers = parser.add_subparsers(dest="command", required=True)

    prioritize = subparsers.add_parser("prioritize", help="Rank tests by failure probability")
    prioritize.add_argument("--history-file", default="data/ml/test_execution_history.csv")
    prioritize.add_argument("--current-suite-file", default="data/ml/current_suite_snapshot.csv")
    prioritize.add_argument("--runtime-budget-fraction", type=float, default=0.50)
    prioritize.add_argument("--target-detection-rate-pct", type=float, default=98.0)
    prioritize.add_argument("--top-n", type=int, default=10)
    prioritize.add_argument("--output-file", default="")
    prioritize.set_defaults(func=run_prioritization)

    logs = subparsers.add_parser("classify-logs", help="Classify defect reports using NLP")
    logs.add_argument("--dataset-file", default="data/ml/defect_reports.csv")
    logs.add_argument("--output-file", default="")
    logs.set_defaults(func=run_log_analysis)

    full = subparsers.add_parser("full-summary", help="Run prioritization and NLP and write combined summary")
    full.add_argument("--history-file", default="data/ml/test_execution_history.csv")
    full.add_argument("--current-suite-file", default="data/ml/current_suite_snapshot.csv")
    full.add_argument("--dataset-file", default="data/ml/defect_reports.csv")
    full.add_argument("--runtime-budget-fraction", type=float, default=0.50)
    full.add_argument("--target-detection-rate-pct", type=float, default=98.0)
    full.add_argument("--log-accuracy-target-pct", type=float, default=88.0)
    full.add_argument("--top-n", type=int, default=10)
    full.add_argument("--output-file", default="reports/ai-optimization-summary.json")
    full.set_defaults(func=run_full_summary)

    llm = subparsers.add_parser("local-llm-assist", help="Generate and score test cases using local LLM")
    llm.add_argument("--requirements-file", default="data/ml/sample_requirement_spec.txt")
    llm.add_argument("--model", default="")
    llm.add_argument("--base-url", default="")
    llm.add_argument("--timeout-seconds", type=int, default=120)
    llm.add_argument("--output-file", default="reports/llm-testcase-assist.json")
    llm.set_defaults(func=run_local_llm_assist)

    defect = subparsers.add_parser(
        "local-llm-defect-intel",
        help="Summarize defects and cluster duplicate reports with local LLM + vector similarity",
    )
    defect.add_argument("--dataset-file", default="data/ml/defect_reports.csv")
    defect.add_argument("--model", default="")
    defect.add_argument("--base-url", default="")
    defect.add_argument("--timeout-seconds", type=int, default=120)
    defect.add_argument("--limit", type=int, default=500)
    defect.add_argument("--similarity-threshold", type=float, default=0.58)
    defect.add_argument("--output-file", default="reports/llm-defect-intel.json")
    defect.set_defaults(func=run_local_llm_defect_intel)

    jira = subparsers.add_parser(
        "local-llm-jira-narrative",
        help="Generate Jira-ready failure narrative from test failure context JSON",
    )
    jira.add_argument("--failure-context-file", default="data/ml/sample_failure_context.json")
    jira.add_argument("--model", default="")
    jira.add_argument("--base-url", default="")
    jira.add_argument("--timeout-seconds", type=int, default=120)
    jira.add_argument("--output-file", default="reports/llm-jira-narrative.json")
    jira.set_defaults(func=run_local_llm_jira_narrative)

    release = subparsers.add_parser(
        "local-llm-release-notes",
        help="Generate leadership-ready release intelligence brief from AI artifacts",
    )
    release.add_argument("--ai-summary-file", default="reports/ai-optimization-summary.json")
    release.add_argument("--defect-intel-file", default="reports/llm-defect-intel.json")
    release.add_argument("--jira-narrative-file", default="reports/llm-jira-narrative.json")
    release.add_argument("--model", default="")
    release.add_argument("--base-url", default="")
    release.add_argument("--timeout-seconds", type=int, default=120)
    release.add_argument("--output-file", default="reports/llm-release-intelligence.json")
    release.set_defaults(func=run_local_llm_release_notes)
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
