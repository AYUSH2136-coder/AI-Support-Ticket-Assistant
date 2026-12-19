"""Exact implementation of the 5 evaluation metrics defined in validation/VALIDATION.md."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from solution.config import AppConfig
from solution.pipeline.processor import process_ticket
from solution.retrieval.retriever import KnowledgeBaseRetriever
from solution.schemas import MetricsReport, MetricsValues, Prediction


def compute_binary_f1(y_true: list[bool], y_pred: list[bool]) -> float:
    """Compute F1 with VALIDATION.md special-case handling."""
    tp = sum(1 for t, p in zip(y_true, y_pred) if t and p)
    fp = sum(1 for t, p in zip(y_true, y_pred) if (not t) and p)
    fn = sum(1 for t, p in zip(y_true, y_pred) if t and (not p))

    if tp == 0 and fp == 0 and fn == 0:
        return 1.0
    if tp == 0:
        return 0.0
    return (2.0 * tp) / (2.0 * tp + fp + fn)


def compute_metrics(
    predictions: list[Prediction],
    gold_items: list[dict[str, Any]],
    *,
    candidate_name: str,
    dataset_name: str,
) -> MetricsReport:
    """Calculate all 5 metrics from predictions and gold labels, rounded to 4 decimals."""
    n = len(gold_items)
    if n == 0 or len(predictions) != n:
        raise ValueError(f"Mismatched counts: {len(predictions)} predictions vs {n} gold items")

    solv_matches = 0
    clarity_true: list[bool] = []
    clarity_pred: list[bool] = []
    tech_true: list[bool] = []
    tech_pred: list[bool] = []
    cite_eligible = 0
    cite_hits = 0
    total_cost = 0.0

    for pred, item in zip(predictions, gold_items):
        gold = item["gold"]
        if pred.solvable_by_ai.value == bool(gold["solvable_by_ai"]):
            solv_matches += 1

        # Positive = unclear ticket (is_clear == False)
        clarity_true.append(not bool(gold["is_clear"]))
        clarity_pred.append(not pred.clarity.is_clear)

        # Positive = requires developer (requires_technical_team == True)
        tech_true.append(bool(gold["requires_technical_team"]))
        tech_pred.append(pred.requires_technical_team)

        gold_sources = set(gold.get("relevant_source_ids") or [])
        if gold_sources:
            cite_eligible += 1
            pred_sources = {c.id for c in pred.citations}
            if pred_sources.intersection(gold_sources):
                cite_hits += 1

        total_cost += pred.telemetry.cost_usd

    metrics = MetricsValues(
        solvability_accuracy=round(solv_matches / n, 4),
        clarity_f1=round(compute_binary_f1(clarity_true, clarity_pred), 4),
        technical_routing_f1=round(compute_binary_f1(tech_true, tech_pred), 4),
        citation_hit_rate=round((cite_hits / cite_eligible) if cite_eligible > 0 else 0.0, 4),
        avg_cost_usd_per_ticket=round(total_cost / n, 4),
    )

    return MetricsReport(
        schema_version="1.0",
        candidate_name=candidate_name,
        dataset=dataset_name,
        n_tickets=n,
        metrics=metrics,
    )


def evaluate_file(
    gold_path: Path,
    out_path: Path,
    cfg: AppConfig,
) -> MetricsReport:
    """Run the assistant on every input in gold_path and write metrics.json to out_path."""
    if not gold_path.exists():
        raise FileNotFoundError(f"Gold file not found: {gold_path}")

    gold_items = json.loads(gold_path.read_text(encoding="utf-8"))
    retriever = KnowledgeBaseRetriever(cfg.index_dir)

    predictions = [
        process_ticket(item["input"], retriever, cfg)
        for item in gold_items
    ]
    report = compute_metrics(
        predictions,
        gold_items,
        candidate_name=cfg.candidate_name,
        dataset_name=gold_path.name,
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(report.model_dump(), indent=2) + "\n",
        encoding="utf-8",
    )
    return report
