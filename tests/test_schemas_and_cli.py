"""Phase 1 unit tests for schemas, config, and CLI skeleton."""

from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import pytest

from solution.cli.commands import build_parser
from solution.config import load_config
from solution.schemas import (
    MetricsReport,
    Prediction,
    TicketInput,
    build_manual_fallback_prediction,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_config_defaults_to_offline_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    cfg = load_config()
    assert cfg.llm_provider == "none"
    assert cfg.llm_enabled is False
    assert cfg.llm_model == "deterministic-baseline"


def test_ticket_input_schema_accepts_practice_inputs() -> None:
    items = json.loads((REPO_ROOT / "data" / "tickets" / "practice_tickets.json").read_text(encoding="utf-8"))
    for item in items:
        parsed = TicketInput.model_validate(item["input"])
        assert parsed.ticket_id == item["input"]["ticket_id"]


def test_prediction_example_matches_pydantic_and_jsonschema() -> None:
    example = json.loads((REPO_ROOT / "examples" / "prediction.example.json").read_text(encoding="utf-8"))
    schema = json.loads((REPO_ROOT / "data" / "schema" / "prediction.schema.json").read_text(encoding="utf-8"))
    pred = Prediction.model_validate(example)
    dumped = pred.to_json_dict()
    jsonschema.validate(instance=dumped, schema=schema)


def test_manual_fallback_prediction_passes_jsonschema() -> None:
    schema = json.loads((REPO_ROOT / "data" / "schema" / "prediction.schema.json").read_text(encoding="utf-8"))
    fallback = build_manual_fallback_prediction(ticket_id="T-90001", latency_ms=12.5)
    dumped = fallback.model_dump(exclude={"debug"})
    jsonschema.validate(instance=dumped, schema=schema)
    assert dumped["visibility"] == "manual"
    assert dumped["solution"] is None
    assert dumped["technical_solution"] is None


def test_metrics_example_matches_schema() -> None:
    example = json.loads((REPO_ROOT / "submission_templates" / "metrics.example.json").read_text(encoding="utf-8"))
    schema = json.loads((REPO_ROOT / "data" / "schema" / "metrics.schema.json").read_text(encoding="utf-8"))
    report = MetricsReport.model_validate(example)
    jsonschema.validate(instance=report.model_dump(), schema=schema)


def test_cli_parser_supports_all_required_commands() -> None:
    parser = build_parser()

    idx = parser.parse_args(["index", "--tickets", "data/tickets/past_tickets.json"])
    assert idx.command == "index"
    assert idx.tickets == Path("data/tickets/past_tickets.json")

    pred = parser.parse_args(["predict", "--input", "my_tickets.jsonl", "--output", "predictions.jsonl"])
    assert pred.command == "predict"
    assert pred.input == Path("my_tickets.jsonl")
    assert pred.output == Path("predictions.jsonl")

    ev = parser.parse_args(["evaluate", "--gold", "data/tickets/practice_tickets.json", "--out", "submission/metrics.json"])
    assert ev.command == "evaluate"
    assert ev.gold == Path("data/tickets/practice_tickets.json")
    assert ev.out == Path("submission/metrics.json")

    vw = parser.parse_args([
        "view",
        "--predictions", "predictions.jsonl",
        "--ticket-id", "T-90001",
        "--role", "developer",
        "--user", "dev_17",
        "--assigned-to", "dev_17",
    ])
    assert vw.command == "view"
    assert vw.role == "developer"
    assert vw.user == "dev_17"
    assert vw.assigned_to == "dev_17"
