"""Simple Python entrypoint for running pytest suites."""

from __future__ import annotations

import argparse
import subprocess
import sys

from ai.test_prioritization import TestPrioritizationEngine


def main() -> int:
    parser = argparse.ArgumentParser(description="Run pytest suites with useful defaults.")
    parser.add_argument("--env", default="dev", help="Environment: dev/qa/prod")
    parser.add_argument("--browser", default="chromium", choices=["chromium", "firefox", "webkit"])
    parser.add_argument("--headed", action="store_true", help="Run browser in headed mode")
    parser.add_argument("--tags", default="", help="Marker expression, e.g. smoke and ui")
    parser.add_argument("--workers", default="auto", help="xdist workers: auto, 2, 4, ...")
    parser.add_argument(
        "--use-ml-prioritization",
        action="store_true",
        help="Select tests by ML failure probability ranking.",
    )
    parser.add_argument("--history-file", default="data/ml/test_execution_history.csv")
    parser.add_argument("--current-suite-file", default="data/ml/current_suite_snapshot.csv")
    parser.add_argument(
        "--runtime-budget-fraction",
        type=float,
        default=0.50,
        help="Fraction of total suite runtime to execute when ML prioritization is enabled.",
    )
    args = parser.parse_args()

    cmd = [
        sys.executable,
        "-m",
        "pytest",
        f"--env={args.env}",
        f"--browser={args.browser}",
        "-n",
        str(args.workers),
    ]
    if args.headed:
        cmd.append("--headed")
    if args.tags:
        cmd.extend(["-m", args.tags])
    if args.use_ml_prioritization:
        engine = TestPrioritizationEngine()
        train_data = engine.load_dataset(args.history_file)
        current_suite = engine.load_dataset(args.current_suite_file)
        engine.train(train_data)
        plan = engine.build_optimized_plan(
            eval_data=current_suite,
            runtime_budget_fraction=args.runtime_budget_fraction,
            target_detection_rate_pct=98.0,
        )
        selected_nodeids = plan.selected_nodeids
        if not selected_nodeids:
            raise ValueError("ML prioritization selected no tests; review input datasets.")
        cmd.extend(selected_nodeids)

    return subprocess.call(cmd)


if __name__ == "__main__":
    raise SystemExit(main())
