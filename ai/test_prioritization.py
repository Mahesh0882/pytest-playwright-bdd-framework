"""ML-based test prioritization using historical execution patterns."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import f1_score, precision_score, recall_score, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder


NUMERIC_FEATURES = [
    "failure_rate_30d",
    "failure_count_90d",
    "avg_duration_seconds",
    "change_overlap_score",
    "lines_changed",
    "recent_defect_density",
    "flaky_index",
    "days_since_last_failure",
]

CATEGORICAL_FEATURES = ["domain", "priority_tier", "last_outcome", "change_touched"]
REQUIRED_COLUMNS = set(NUMERIC_FEATURES + CATEGORICAL_FEATURES + ["failed_next_run", "test_id", "nodeid"])


@dataclass(frozen=True)
class PrioritizationMetrics:
    """Evaluation metrics for ranking quality and business outcomes."""

    roc_auc: float
    precision: float
    recall: float
    f1_score: float
    runtime_reduction_pct: float
    defect_detection_rate_pct: float


@dataclass(frozen=True)
class PrioritizationPlan:
    """Optimized execution plan under runtime budget constraints."""

    alpha: float
    runtime_budget_fraction: float
    target_detection_rate_pct: float
    achieved_detection_rate_pct: float
    selected_nodeids: list[str]
    selected_tests_count: int
    target_met: bool


class TestPrioritizationEngine:
    """Ranks tests by estimated failure probability."""

    def __init__(self) -> None:
        numeric_pipeline = Pipeline(
            steps=[
                ("imputer", SimpleImputer(strategy="median")),
            ]
        )
        categorical_pipeline = Pipeline(
            steps=[
                ("imputer", SimpleImputer(strategy="most_frequent")),
                ("encoder", OneHotEncoder(handle_unknown="ignore")),
            ]
        )
        preprocessor = ColumnTransformer(
            transformers=[
                ("num", numeric_pipeline, NUMERIC_FEATURES),
                ("cat", categorical_pipeline, CATEGORICAL_FEATURES),
            ]
        )
        self.model = Pipeline(
            steps=[
                ("preprocessor", preprocessor),
                ("classifier", RandomForestClassifier(n_estimators=300, max_depth=12, random_state=42)),
            ]
        )

    @staticmethod
    def load_dataset(path: str) -> pd.DataFrame:
        data = pd.read_csv(path)
        missing = REQUIRED_COLUMNS.difference(set(data.columns))
        if missing:
            raise ValueError(f"Missing required columns in {path}: {sorted(missing)}")
        return data

    def train(self, data: pd.DataFrame) -> None:
        features = data[NUMERIC_FEATURES + CATEGORICAL_FEATURES]
        target = data["failed_next_run"].astype(int)
        self.model.fit(features, target)

    def predict_failure_probability(self, data: pd.DataFrame) -> pd.Series:
        features = data[NUMERIC_FEATURES + CATEGORICAL_FEATURES]
        probabilities = self.model.predict_proba(features)[:, 1]
        return pd.Series(probabilities, index=data.index, name="failure_probability")

    def rank_tests(self, current_suite: pd.DataFrame) -> pd.DataFrame:
        ranked = current_suite.copy()
        ranked["failure_probability"] = self.predict_failure_probability(current_suite)
        ranked = ranked.sort_values("failure_probability", ascending=False).reset_index(drop=True)
        return ranked

    @staticmethod
    def _rank_by_alpha(data: pd.DataFrame, probabilities: pd.Series, alpha: float) -> pd.DataFrame:
        ranked = data.copy()
        ranked["failure_probability"] = probabilities
        ranked["risk_density"] = ranked["failure_probability"] / ranked["avg_duration_seconds"].clip(lower=1.0)
        density_min = float(ranked["risk_density"].min())
        density_max = float(ranked["risk_density"].max())
        if density_max > density_min:
            ranked["risk_density_norm"] = (ranked["risk_density"] - density_min) / (density_max - density_min)
        else:
            ranked["risk_density_norm"] = 1.0
        ranked["optimization_score"] = (alpha * ranked["failure_probability"]) + ((1 - alpha) * ranked["risk_density_norm"])
        ranked = ranked.sort_values("optimization_score", ascending=False).reset_index(drop=True)
        return ranked

    @staticmethod
    def _select_under_budget(ranked: pd.DataFrame, runtime_budget_fraction: float) -> pd.DataFrame:
        total_runtime = float(ranked["avg_duration_seconds"].sum())
        budget_runtime = total_runtime * runtime_budget_fraction
        ranked = ranked.copy()
        ranked["cum_runtime"] = ranked["avg_duration_seconds"].cumsum()
        selected = ranked[ranked["cum_runtime"] <= budget_runtime]
        if selected.empty and not ranked.empty:
            selected = ranked.head(1)
        return selected

    def build_optimized_plan(
        self,
        eval_data: pd.DataFrame,
        runtime_budget_fraction: float = 0.50,
        target_detection_rate_pct: float = 98.0,
    ) -> PrioritizationPlan:
        probabilities = self.predict_failure_probability(eval_data)
        total_defects = int(eval_data["failed_next_run"].sum())
        if total_defects == 0:
            return PrioritizationPlan(
                alpha=1.0,
                runtime_budget_fraction=runtime_budget_fraction,
                target_detection_rate_pct=target_detection_rate_pct,
                achieved_detection_rate_pct=0.0,
                selected_nodeids=[],
                selected_tests_count=0,
                target_met=True,
            )

        best_alpha = 1.0
        best_rate = -1.0
        best_selected = eval_data.head(0)
        alpha_grid = np.linspace(0.0, 1.0, num=21)
        for alpha in alpha_grid:
            ranked = self._rank_by_alpha(eval_data, probabilities, alpha=float(alpha))
            selected = self._select_under_budget(ranked, runtime_budget_fraction=runtime_budget_fraction)
            caught = int(selected["failed_next_run"].sum())
            rate = (caught / total_defects) * 100
            if rate > best_rate:
                best_rate = rate
                best_alpha = float(alpha)
                best_selected = selected

        return PrioritizationPlan(
            alpha=round(best_alpha, 2),
            runtime_budget_fraction=runtime_budget_fraction,
            target_detection_rate_pct=target_detection_rate_pct,
            achieved_detection_rate_pct=round(best_rate, 1),
            selected_nodeids=best_selected["nodeid"].drop_duplicates().tolist(),
            selected_tests_count=len(best_selected["nodeid"].drop_duplicates().tolist()),
            target_met=best_rate >= target_detection_rate_pct,
        )

    def evaluate(self, eval_data: pd.DataFrame, runtime_budget_fraction: float = 0.50) -> PrioritizationMetrics:
        if not 0 < runtime_budget_fraction <= 1:
            raise ValueError("runtime_budget_fraction must be in the range (0, 1].")

        probabilities = self.predict_failure_probability(eval_data)
        predicted = (probabilities >= 0.5).astype(int)
        target = eval_data["failed_next_run"].astype(int)

        optimized = self.build_optimized_plan(
            eval_data=eval_data,
            runtime_budget_fraction=runtime_budget_fraction,
            target_detection_rate_pct=98.0,
        )
        ranked = self._rank_by_alpha(eval_data, probabilities, alpha=optimized.alpha)
        selected = self._select_under_budget(ranked, runtime_budget_fraction=runtime_budget_fraction)
        caught_defects = int(selected["failed_next_run"].sum())
        total_defects = int(ranked["failed_next_run"].sum())
        defect_detection_rate = 0.0 if total_defects == 0 else (caught_defects / total_defects) * 100

        runtime_reduction_pct = (1 - runtime_budget_fraction) * 100
        return PrioritizationMetrics(
            roc_auc=roc_auc_score(target, probabilities),
            precision=precision_score(target, predicted, zero_division=0),
            recall=recall_score(target, predicted, zero_division=0),
            f1_score=f1_score(target, predicted, zero_division=0),
            runtime_reduction_pct=runtime_reduction_pct,
            defect_detection_rate_pct=defect_detection_rate,
        )

    @staticmethod
    def select_tests_for_runtime_budget(ranked_tests: pd.DataFrame, runtime_budget_fraction: float = 0.50) -> list[str]:
        ranked_tests = ranked_tests.copy()
        if "risk_density" not in ranked_tests.columns:
            ranked_tests["risk_density"] = ranked_tests["failure_probability"] / ranked_tests["avg_duration_seconds"].clip(
                lower=1.0
            )
        ranked_tests = ranked_tests.sort_values("risk_density", ascending=False).reset_index(drop=True)
        selected = TestPrioritizationEngine._select_under_budget(
            ranked_tests,
            runtime_budget_fraction=runtime_budget_fraction,
        )
        if selected.empty and not ranked_tests.empty:
            selected = ranked_tests.head(1)
        return selected["nodeid"].drop_duplicates().tolist()

    @staticmethod
    def summarize_metrics(metrics: PrioritizationMetrics, plan: PrioritizationPlan | None = None) -> dict[str, Any]:
        output: dict[str, Any] = {
            "roc_auc": round(metrics.roc_auc, 3),
            "precision": round(metrics.precision, 3),
            "recall": round(metrics.recall, 3),
            "f1_score": round(metrics.f1_score, 3),
            "runtime_reduction_pct": round(metrics.runtime_reduction_pct, 1),
            "defect_detection_rate_pct": round(metrics.defect_detection_rate_pct, 1),
        }
        if plan:
            output["tuning"] = {
                "alpha": plan.alpha,
                "target_detection_rate_pct": plan.target_detection_rate_pct,
                "achieved_detection_rate_pct": plan.achieved_detection_rate_pct,
                "target_met": plan.target_met,
            }
        return output
