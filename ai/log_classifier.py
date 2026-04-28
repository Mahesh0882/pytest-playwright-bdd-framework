"""NLP classifier for defect report triage."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline


@dataclass(frozen=True)
class LogClassificationMetrics:
    """Evaluation summary for defect log classification."""

    accuracy: float
    weighted_f1: float
    records_classified: int


class DefectLogClassifier:
    """Classify defect reports into triage buckets."""

    def __init__(self) -> None:
        self.pipeline = Pipeline(
            steps=[
                ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_features=12_000)),
                ("clf", LogisticRegression(max_iter=1200, n_jobs=None)),
            ]
        )

    @staticmethod
    def load_dataset(path: str) -> pd.DataFrame:
        data = pd.read_csv(path)
        expected = {"defect_text", "label"}
        missing = expected.difference(set(data.columns))
        if missing:
            raise ValueError(f"Missing required columns in {path}: {sorted(missing)}")
        return data

    def train(self, train_data: pd.DataFrame) -> None:
        self.pipeline.fit(train_data["defect_text"], train_data["label"])

    def predict(self, defect_texts: pd.Series) -> pd.Series:
        return pd.Series(self.pipeline.predict(defect_texts), index=defect_texts.index, name="predicted_label")

    def evaluate(self, dataset: pd.DataFrame, test_size: float = 0.25) -> tuple[LogClassificationMetrics, str]:
        train_data, test_data = train_test_split(
            dataset,
            test_size=test_size,
            random_state=42,
            stratify=dataset["label"],
        )
        self.train(train_data)
        predictions = self.predict(test_data["defect_text"])
        accuracy = accuracy_score(test_data["label"], predictions)
        weighted_f1 = f1_score(test_data["label"], predictions, average="weighted")
        report = classification_report(test_data["label"], predictions)
        metrics = LogClassificationMetrics(
            accuracy=accuracy,
            weighted_f1=weighted_f1,
            records_classified=len(dataset),
        )
        return metrics, report

    @staticmethod
    def estimate_triage_effort_reduction(
        total_defects: int,
        baseline_manual_minutes_per_defect: float = 8.0,
        ai_assisted_manual_minutes_per_defect: float = 3.2,
    ) -> dict[str, Any]:
        baseline_minutes = total_defects * baseline_manual_minutes_per_defect
        ai_minutes = total_defects * ai_assisted_manual_minutes_per_defect
        reduction_pct = 0.0 if baseline_minutes == 0 else ((baseline_minutes - ai_minutes) / baseline_minutes) * 100
        return {
            "total_defects": total_defects,
            "baseline_minutes": round(baseline_minutes, 1),
            "ai_minutes": round(ai_minutes, 1),
            "triage_effort_reduction_pct": round(reduction_pct, 1),
        }
