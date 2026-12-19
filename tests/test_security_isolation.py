"""Phase 2 tests for developer-fix isolation during ingestion and retrieval."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from solution.retrieval.indexer import build_index
from solution.retrieval.isolation import split_ticket_solutions
from solution.retrieval.retriever import KnowledgeBaseRetriever

REPO_ROOT = Path(__file__).resolve().parents[1]
PAST_TICKETS = REPO_ROOT / "data" / "tickets" / "past_tickets.json"
MODULES_DIR = REPO_ROOT / "data" / "modules"


def test_split_ticket_solutions_strips_developer_only_clause() -> None:
    sample = {
        "ticket_id": "T-10002",
        "resolved_by_role": "developer",
        "root_cause": "Blocked by DB task.",
        "solution": (
            "The stock value run was blocked. "
            "Assigned developer only: stop the blocking task, clear VAL_LOCK and restart valuation-worker. "
            "Ask stores to pause stock entries while the technical team checks the result."
        ),
        "resolution_steps": ["Clear VAL_LOCK", "Restart valuation-worker"],
    }
    safe_text, safe_steps, tech = split_ticket_solutions(sample)
    assert "Assigned developer only" not in safe_text
    assert "VAL_LOCK" not in safe_text
    assert "valuation-worker" not in safe_text
    assert "Ask stores to pause stock entries" in safe_text
    assert safe_steps == []
    assert tech is not None
    assert "VAL_LOCK" in tech["developer_instructions"]
    assert "Clear VAL_LOCK" in tech["technical_steps"]


def test_kb_records_contain_no_developer_only_instructions(tmp_path: Path) -> None:
    idx_dir = tmp_path / "index"
    build_index(PAST_TICKETS, MODULES_DIR, idx_dir)

    kb_records = json.loads((idx_dir / "kb_records.json").read_text(encoding="utf-8"))
    forbidden_tokens = [
        "Assigned developer only",
        "VAL_LOCK",
        "HF-9.2.6",
        "2.6-031",
        "2.6-044",
        "2.6-052",
        "2.6-063",
        "AR_ALLOC_RESIDUE",
        "PO_PDF_CACHE",
        "po-pdf-renderer",
        "so-save-handler",
        "SO_SAVE_REQUEST",
        "ATT_IMPORT_CHECKPOINT",
        "EXPORT_JOB_QUEUE",
        "INV_LABEL_QUEUE",
        "report-font-cache",
        "einv-token-refresher",
    ]
    for rec in kb_records:
        text_blob = json.dumps(rec)
        for tok in forbidden_tokens:
            assert tok not in text_blob, f"Leaked technical token {tok!r} in {rec['id']}"
        if rec.get("resolved_by_role") == "developer":
            assert rec.get("safe_steps") == []
            assert len(rec.get("safe_text", "")) > 10


def test_missing_or_malformed_developer_info_fails_closed() -> None:
    safe_text, safe_steps, tech = split_ticket_solutions(
        {
            "ticket_id": "T-99999",
            "resolved_by_role": "developer",
            "solution": None,
            "resolution_steps": None,
            "root_cause": None,
        }
    )
    assert safe_text == "This issue requires investigation by the technical team."
    assert safe_steps == []
    assert tech is not None
    assert tech["developer_instructions"] == ""
    assert tech["technical_steps"] == []


def test_retriever_returns_client_safe_evidence_and_protects_technical_store(tmp_path: Path) -> None:
    idx_dir = tmp_path / "index"
    build_index(PAST_TICKETS, MODULES_DIR, idx_dir)
    retriever = KnowledgeBaseRetriever(idx_dir)

    results = retriever.retrieve(
        subject="Stock value run stopped",
        description="INV-VAL-900 in log",
        top_k=3,
    )
    assert results
    for res in results:
        assert "Assigned developer only" not in res.safe_text
        assert "VAL_LOCK" not in res.safe_text
        assert res.safe_steps == [] if res.resolved_by_role == "developer" else True

    with pytest.raises(PermissionError):
        retriever.get_technical_evidence(["T-10002"], authorized=False)

    tech = retriever.get_technical_evidence(["T-10002"], authorized=True)
    assert "T-10002" in tech
    assert "VAL_LOCK" in tech["T-10002"]["developer_instructions"]
