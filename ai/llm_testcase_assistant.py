"""Local-LLM helpers for test generation and rubric scoring."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from ai.local_llm import LocalLLMClient


TESTCASE_SYSTEM_PROMPT = """You are a senior QA automation architect.
Generate high-quality, non-hallucinated test cases from requirement text.
Output STRICT JSON with this schema:
{
  "test_cases": [
    {
      "id": "TC-XXX",
      "title": "short title",
      "preconditions": ["..."],
      "steps": ["..."],
      "expected_results": ["..."],
      "type": "positive|negative|boundary",
      "priority": "p0|p1|p2"
    }
  ]
}
Do not output markdown. Do not add fields outside schema.
"""


RUBRIC_SYSTEM_PROMPT = """You are a strict test quality evaluator.
Score generated test cases using this 6-dimension rubric:
1) Instruction Following
2) Truthfulness
3) Correctness
4) Verbosity
5) Writing Quality
6) Overall Quality
Each score range: 1-5.
Output STRICT JSON:
{
  "scores": {
    "instruction_following": 1-5,
    "truthfulness": 1-5,
    "correctness": 1-5,
    "verbosity": 1-5,
    "writing_quality": 1-5,
    "overall_quality": 1-5
  },
  "issues": ["..."],
  "hallucination_risks": ["..."],
  "recommendations": ["..."]
}
No markdown.
"""

DEFECT_SUMMARY_SYSTEM_PROMPT = """You are a senior incident triage engineer.
Given clustered defect reports, produce concise actionable summaries.
Output STRICT JSON:
{
  "cluster_summaries": [
    {
      "cluster_id": 1,
      "theme": "short theme",
      "probable_root_causes": ["..."],
      "impact": "high|medium|low",
      "recommended_owner": "api|ui|infra|data|hardware",
      "recommended_actions": ["..."]
    }
  ]
}
No markdown.
"""

JIRA_NARRATIVE_SYSTEM_PROMPT = """You are an SDET writing Jira-ready failure narratives.
Given test failure context, generate concise and evidence-backed narrative.
Output STRICT JSON:
{
  "summary": "...",
  "description": "...",
  "steps_to_reproduce": ["..."],
  "expected_result": "...",
  "actual_result": "...",
  "attachments_to_include": ["..."],
  "labels": ["automation", "regression", "..."],
  "severity": "S1|S2|S3|S4"
}
No markdown.
"""

RELEASE_BRIEF_SYSTEM_PROMPT = """You are a principal QA lead writing a release intelligence brief for leadership.
Input includes: AI optimization summary, defect cluster insights, and Jira-style failure narrative.
Output STRICT JSON:
{
  "release_readiness": "go|conditional-go|no-go",
  "executive_summary": "...",
  "quality_signals": ["..."],
  "top_risks": ["..."],
  "mitigations": ["..."],
  "recommended_actions_24h": ["..."],
  "recommended_actions_7d": ["..."],
  "stakeholder_notes": {
    "engineering": "...",
    "qa": "...",
    "product": "...",
    "compliance": "..."
  }
}
No markdown.
"""


@dataclass(frozen=True)
class LLMTestcaseResult:
    """Structured output from local LLM generation and scoring."""

    model: str
    requirement_excerpt: str
    test_cases: list[dict[str, Any]]
    rubric_scores: dict[str, int]
    issues: list[str]
    hallucination_risks: list[str]
    recommendations: list[str]


@dataclass(frozen=True)
class DefectClusterResult:
    """Structured defect clustering and summary result."""

    model: str
    total_reports: int
    clusters: list[dict[str, Any]]
    cluster_summaries: list[dict[str, Any]]


def _safe_json_parse(raw: str, fallback: dict[str, Any]) -> dict[str, Any]:
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return fallback


def generate_and_score(requirement_text: str, client: LocalLLMClient) -> LLMTestcaseResult:
    generation_raw = client.generate(
        system_prompt=TESTCASE_SYSTEM_PROMPT,
        user_prompt=f"Requirement specification:\n{requirement_text}",
        temperature=0.2,
    )
    generation = _safe_json_parse(generation_raw, {"test_cases": []})

    rubric_raw = client.generate(
        system_prompt=RUBRIC_SYSTEM_PROMPT,
        user_prompt=(
            "Requirement:\n"
            f"{requirement_text}\n\n"
            "Generated test cases JSON:\n"
            f"{json.dumps(generation, indent=2)}"
        ),
        temperature=0.1,
    )
    rubric = _safe_json_parse(
        rubric_raw,
        {
            "scores": {
                "instruction_following": 0,
                "truthfulness": 0,
                "correctness": 0,
                "verbosity": 0,
                "writing_quality": 0,
                "overall_quality": 0,
            },
            "issues": ["Rubric parser fallback: LLM output was not valid JSON."],
            "hallucination_risks": [],
            "recommendations": [],
        },
    )

    return LLMTestcaseResult(
        model=client.model,
        requirement_excerpt=requirement_text[:500],
        test_cases=list(generation.get("test_cases", [])),
        rubric_scores=dict(rubric.get("scores", {})),
        issues=list(rubric.get("issues", [])),
        hallucination_risks=list(rubric.get("hallucination_risks", [])),
        recommendations=list(rubric.get("recommendations", [])),
    )


def _cluster_reports(reports: list[str], similarity_threshold: float = 0.58) -> list[list[int]]:
    if not reports:
        return []
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=1)
    matrix = vectorizer.fit_transform(reports)
    sim = cosine_similarity(matrix)
    visited = set()
    clusters: list[list[int]] = []
    for idx in range(len(reports)):
        if idx in visited:
            continue
        stack = [idx]
        cluster = []
        while stack:
            node = stack.pop()
            if node in visited:
                continue
            visited.add(node)
            cluster.append(node)
            for neighbor in range(len(reports)):
                if neighbor not in visited and sim[node][neighbor] >= similarity_threshold:
                    stack.append(neighbor)
        clusters.append(sorted(cluster))
    return sorted(clusters, key=len, reverse=True)


def summarize_and_cluster_defects(
    defect_rows: list[dict[str, Any]],
    client: LocalLLMClient,
    similarity_threshold: float = 0.58,
) -> DefectClusterResult:
    texts = [str(row.get("defect_text", "")).strip() for row in defect_rows if str(row.get("defect_text", "")).strip()]
    clusters_idx = _cluster_reports(texts, similarity_threshold=similarity_threshold)
    clusters: list[dict[str, Any]] = []
    for i, indexes in enumerate(clusters_idx, start=1):
        member_texts = [texts[j] for j in indexes]
        clusters.append({"cluster_id": i, "size": len(member_texts), "examples": member_texts[:5]})

    cluster_payload = {"clusters": clusters}
    summary_raw = client.generate(
        system_prompt=DEFECT_SUMMARY_SYSTEM_PROMPT,
        user_prompt=f"Cluster payload:\n{json.dumps(cluster_payload, indent=2)}",
        temperature=0.1,
    )
    parsed = _safe_json_parse(summary_raw, {"cluster_summaries": []})
    return DefectClusterResult(
        model=client.model,
        total_reports=len(texts),
        clusters=clusters,
        cluster_summaries=list(parsed.get("cluster_summaries", [])),
    )


def generate_jira_failure_narrative(
    failure_context: dict[str, Any],
    client: LocalLLMClient,
) -> dict[str, Any]:
    narrative_raw = client.generate(
        system_prompt=JIRA_NARRATIVE_SYSTEM_PROMPT,
        user_prompt=f"Failure context JSON:\n{json.dumps(failure_context, indent=2)}",
        temperature=0.1,
    )
    fallback = {
        "summary": "Automation failure narrative generation fallback",
        "description": "LLM returned non-JSON output; review raw run artifacts.",
        "steps_to_reproduce": [],
        "expected_result": "",
        "actual_result": "",
        "attachments_to_include": ["reports/report.html", "reports/allure-results", "reports/logs"],
        "labels": ["automation", "needs-review"],
        "severity": "S3",
    }
    return _safe_json_parse(narrative_raw, fallback)


def load_defect_rows_from_csv(path: str, limit: int = 500) -> list[dict[str, Any]]:
    data = pd.read_csv(path).head(limit)
    return data.to_dict(orient="records")


def generate_release_intelligence_brief(
    ai_summary: dict[str, Any],
    defect_intel: dict[str, Any],
    jira_narrative: dict[str, Any],
    client: LocalLLMClient,
) -> dict[str, Any]:
    prompt_payload = {
        "ai_summary": ai_summary,
        "defect_intel": defect_intel,
        "jira_narrative": jira_narrative,
    }
    raw = client.generate(
        system_prompt=RELEASE_BRIEF_SYSTEM_PROMPT,
        user_prompt=f"Release signals JSON:\n{json.dumps(prompt_payload, indent=2)}",
        temperature=0.1,
    )
    fallback = {
        "release_readiness": "conditional-go",
        "executive_summary": "LLM response parsing fallback. Review input artifacts directly.",
        "quality_signals": [],
        "top_risks": ["LLM output invalid JSON"],
        "mitigations": ["Manual QA review of source artifacts"],
        "recommended_actions_24h": [],
        "recommended_actions_7d": [],
        "stakeholder_notes": {
            "engineering": "",
            "qa": "",
            "product": "",
            "compliance": "",
        },
    }
    return _safe_json_parse(raw, fallback)
