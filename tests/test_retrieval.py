"""Phase 2 tests for knowledge-base indexing and hybrid retrieval."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from solution.retrieval.indexer import build_index
from solution.retrieval.retriever import KnowledgeBaseRetriever

REPO_ROOT = Path(__file__).resolve().parents[1]
PAST_TICKETS = REPO_ROOT / "data" / "tickets" / "past_tickets.json"
PRACTICE_TICKETS = REPO_ROOT / "data" / "tickets" / "practice_tickets.json"
MODULES_DIR = REPO_ROOT / "data" / "modules"


@pytest.fixture()
def built_index(tmp_path: Path) -> Path:
    idx_dir = tmp_path / "index"
    build_index(PAST_TICKETS, MODULES_DIR, idx_dir)
    return idx_dir


def test_index_is_repeatable_and_excludes_practice_tickets(tmp_path: Path) -> None:
    idx1 = tmp_path / "idx1"
    idx2 = tmp_path / "idx2"
    m1 = build_index(PAST_TICKETS, MODULES_DIR, idx1)
    m2 = build_index(PAST_TICKETS, MODULES_DIR, idx2)

    assert m1 == m2
    assert m1.n_tickets == 60
    assert m1.n_module_notes == 5
    assert m1.n_technical_records == 10

    practice_ids = {
        item["input"]["ticket_id"]
        for item in json.loads(PRACTICE_TICKETS.read_text(encoding="utf-8"))
    }
    assert practice_ids.isdisjoint(set(m1.valid_source_ids))


def test_refuses_to_index_practice_tickets(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="practice_tickets.json"):
        build_index(PRACTICE_TICKETS, MODULES_DIR, tmp_path / "bad_idx")


def test_exact_error_code_retrieval(built_index: Path) -> None:
    retriever = KnowledgeBaseRetriever(built_index)
    results = retriever.retrieve(
        subject="Valuation stuck",
        description="Getting INV-VAL-900 when running stock value.",
        top_k=5,
    )
    top_ids = [r.source_id for r in results]
    assert "T-10002" in top_ids or "T-10015" in top_ids
    assert all(0.0 <= r.relevance <= 1.0 for r in results)
    assert all(retriever.is_valid_source_id(r.source_id) for r in results)


def test_exact_error_code_outranks_unrelated_lexical_matches(built_index: Path) -> None:
    retriever = KnowledgeBaseRetriever(built_index)
    # Query has unrelated words ("bill", "customer", "order") plus exact code FIN-AP-217
    results = retriever.retrieve(
        subject="Customer order bill",
        description="Customer order bill issue, screen shows FIN-AP-217.",
        top_k=5,
    )
    assert results
    assert results[0].source_id == "T-10001"
    assert "FIN-AP-217" in results[0].matched_codes
    assert 0.0 < results[0].relevance <= 1.0


def test_attachments_text_is_used_for_retrieval(built_index: Path) -> None:
    retriever = KnowledgeBaseRetriever(built_index)
    results = retriever.retrieve(
        subject="Bill issue",
        description="Cannot post.",
        attachments_text="Error popup: FIN-AP-217 closed period",
        top_k=5,
    )
    assert any(r.source_id == "T-10001" for r in results)


def test_module_note_retrieval(built_index: Path) -> None:
    retriever = KnowledgeBaseRetriever(built_index)
    results = retriever.retrieve(
        subject="Petty cash voucher",
        description="Petty cash voucher preview cuts off the reason on the wide voucher layout.",
        top_k=5,
    )
    assert any(r.source_id == "MOD-FINANCE" and r.source_type == "module_note" for r in results)


def test_citation_validation(built_index: Path) -> None:
    retriever = KnowledgeBaseRetriever(built_index)
    assert retriever.is_valid_source_id("T-10001") is True
    assert retriever.is_valid_source_id("MOD-SALES") is True
    assert retriever.is_valid_source_id("T-99999") is False
    assert retriever.is_valid_source_id("MOD-FAKE") is False


def test_empty_and_malformed_inputs(tmp_path: Path, built_index: Path) -> None:
    retriever = KnowledgeBaseRetriever(built_index)
    assert retriever.retrieve(subject="", description="", attachments_text=None) == []
    assert retriever.retrieve(subject="   ", description="...", attachments_text="") == []

    # Malformed ticket records (missing ticket_id or non-dict) are skipped gracefully
    bad_file = tmp_path / "mixed.json"
    bad_file.write_text(
        json.dumps([
            "not-a-dict",
            {"subject": "no id"},
            {"ticket_id": "T-10001", "subject": "Bill", "description": "FIN-AP-217", "solution": "Reopen month."},
        ]),
        encoding="utf-8",
    )
    m = build_index(bad_file, MODULES_DIR, tmp_path / "mixed_idx")
    assert m.n_tickets == 1
