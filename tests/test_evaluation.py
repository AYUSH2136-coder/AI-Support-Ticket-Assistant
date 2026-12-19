"""Phase 4 unit tests for evaluation metrics matching validation/VALIDATION.md."""

from __future__ import annotations

import json
from pathlib import Path

import jsonschema

from solution.evaluation.metrics import compute_binary_f1, compute_metrics
from solution.schemas import build_manual_fallback_prediction

REPO_ROOT = Path(__file__).resolve().parents[1]
METRICS_SCHEMA = json.loads((REPO_ROOT / "data" / "schema" / "metrics.schema.json").read_text(encoding="utf-8"))


def test_binary_f1_special_cases() -> None:
    assert compute_binary_f1([False, False], [False, False]) == 1.0
    assert compute_binary_f1([True, False], [False, False]) == 0.0
    assert compute_binary_f1([True, True, False], [True, False, True]) == 0.5


def test_compute_metrics_matches_schema_and_rounding() -> None:
    gold_items = [
        {
            "input": {"ticket_id": "T-90001"},
            "gold": {
                "solvable_by_ai": False,
                "is_clear": False,
                "requires_technical_team": False,
                "relevant_source_ids": [],
            },
        },
        {
            "input": {"ticket_id": "T-90002"},
            "gold": {
                "solvable_by_ai": True,
                "is_clear": True,
                "requires_technical_team": False,
                "relevant_source_ids": ["T-10001"],
            },
        },
    ]
    preds = [
        build_manual_fallback_prediction("T-90001"),
        build_manual_fallback_prediction("T-90002"),
    ]
    report = compute_metrics(
        preds,
        gold_items,
        candidate_name="Test Candidate",
        dataset_name="practice_tickets.json",
    )
    dumped = report.model_dump()
    jsonschema.validate(instance=dumped, schema=METRICS_SCHEMA)
    assert dumped["metrics"]["solvability_accuracy"] == 0.5
    assert dumped["metrics"]["clarity_f1"] == 0.6667
    assert dumped["metrics"]["technical_routing_f1"] == 1.0
    assert dumped["metrics"]["citation_hit_rate"] == 0.0
    assert dumped["metrics"]["avg_cost_usd_per_ticket"] == 0.0
