"""Repeatable local index builder for past_tickets.json and data/modules/*.txt."""

from __future__ import annotations

import json
import pickle
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from solution.retrieval.isolation import split_ticket_solutions

MODULE_FILE_TO_ID = {
    "finance": "MOD-FINANCE",
    "hr_payroll": "MOD-HR_PAYROLL",
    "inventory": "MOD-INVENTORY",
    "procurement": "MOD-PROCUREMENT",
    "sales": "MOD-SALES",
}

_TOKEN_RE = re.compile(r"[a-z0-9_]+(?:-[a-z0-9_]+)*", re.IGNORECASE)


def tokenize(text: str) -> list[str]:
    """Deterministic lowercase tokenizer preserving hyphenated codes."""
    return _TOKEN_RE.findall(text.lower())


@dataclass(frozen=True)
class IndexManifest:
    """Metadata and valid source IDs for the built knowledge base."""

    n_tickets: int
    n_module_notes: int
    n_technical_records: int
    valid_source_ids: list[str]


def _load_past_tickets(tickets_path: Path) -> list[dict[str, Any]]:
    if tickets_path.name.lower() == "practice_tickets.json":
        raise ValueError("Refusing to index practice_tickets.json; it is reserved for evaluation only.")
    if not tickets_path.exists():
        raise FileNotFoundError(f"Tickets file not found: {tickets_path}")

    raw = json.loads(tickets_path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError(f"Expected a JSON list in {tickets_path}")
    return [item for item in raw if isinstance(item, dict) and item.get("ticket_id")]


def _load_module_notes(modules_dir: Path) -> list[dict[str, Any]]:
    notes: list[dict[str, Any]] = []
    if not modules_dir.exists():
        return notes
    for path in sorted(modules_dir.glob("*.txt")):
        stem = path.stem.lower()
        mod_id = MODULE_FILE_TO_ID.get(stem, f"MOD-{stem.upper()}")
        text = path.read_text(encoding="utf-8").strip()
        if not text:
            continue
        notes.append(
            {
                "id": mod_id,
                "source_type": "module_note",
                "module": stem if stem in MODULE_FILE_TO_ID else "other",
                "title": f"{stem} support notes",
                "safe_text": text,
                "safe_steps": [],
                "error_codes": [],
                "config_keys": [],
                "resolved_by_role": "support",
                "has_technical_evidence": False,
                "search_text": f"{mod_id} {stem} {text}",
            }
        )
    return notes


def build_index(tickets_path: Path, modules_dir: Path, index_dir: Path) -> IndexManifest:
    """Build a repeatable local retrieval index with strict developer-fix isolation."""
    raw_tickets = _load_past_tickets(tickets_path)
    module_records = _load_module_notes(modules_dir)

    kb_records: list[dict[str, Any]] = []
    technical_records: dict[str, dict[str, Any]] = {}
    code_lookup: dict[str, list[str]] = {}

    for t in sorted(raw_tickets, key=lambda x: str(x.get("ticket_id", ""))):
        tid = str(t.get("ticket_id", "")).strip()
        if not tid:
            continue

        subject = str(t.get("subject") or "").strip()
        description = str(t.get("description") or "").strip()
        attachments = str(t.get("attachments_text") or "").strip()
        module = str(t.get("module") or "other").strip().lower() or "other"
        role = str(t.get("resolved_by_role") or "support").strip().lower() or "support"
        error_codes = [str(c).strip().upper() for c in (t.get("error_codes") or []) if str(c).strip()]
        config_keys = [str(k).strip().upper() for k in (t.get("config_keys") or []) if str(k).strip()]

        safe_solution, safe_steps, tech_evidence = split_ticket_solutions(t)
        if tech_evidence is not None:
            technical_records[tid] = tech_evidence

        for code in error_codes + config_keys:
            code_lookup.setdefault(code, [])
            if tid not in code_lookup[code]:
                code_lookup[code].append(tid)

        # Search text intentionally uses symptom/context + client-safe solution only,
        # never developer-only fix steps.
        search_parts = [
            tid,
            module,
            subject,
            description,
            attachments,
            " ".join(error_codes),
            " ".join(config_keys),
            safe_solution,
        ]
        kb_records.append(
            {
                "id": tid,
                "source_type": "ticket",
                "module": module,
                "title": subject,
                "description": description,
                "safe_text": safe_solution,
                "safe_steps": safe_steps,
                "error_codes": error_codes,
                "config_keys": config_keys,
                "resolved_by_role": role,
                "has_technical_evidence": tech_evidence is not None,
                "search_text": " ".join(p for p in search_parts if p),
            }
        )

    all_records = kb_records + module_records
    corpus = [rec["search_text"] for rec in all_records]

    vectorizer = TfidfVectorizer(
        lowercase=True,
        ngram_range=(1, 2),
        sublinear_tf=True,
        min_df=1,
    )
    tfidf_matrix = vectorizer.fit_transform(corpus) if corpus else None

    # Lightweight BM25 statistics
    tokenized_docs = [tokenize(doc) for doc in corpus]
    doc_lens = np.array([len(d) for d in tokenized_docs], dtype=float)
    avgdl = float(doc_lens.mean()) if len(doc_lens) > 0 else 1.0
    df_counts: dict[str, int] = {}
    tf_docs: list[dict[str, int]] = []
    for doc_tokens in tokenized_docs:
        tf: dict[str, int] = {}
        for tok in doc_tokens:
            tf[tok] = tf.get(tok, 0) + 1
        tf_docs.append(tf)
        for tok in tf:
            df_counts[tok] = df_counts.get(tok, 0) + 1

    index_dir.mkdir(parents=True, exist_ok=True)
    (index_dir / "kb_records.json").write_text(
        json.dumps(all_records, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (index_dir / "technical_records.json").write_text(
        json.dumps(technical_records, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (index_dir / "code_lookup.json").write_text(
        json.dumps(code_lookup, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    with (index_dir / "lexical_index.pkl").open("wb") as f:
        pickle.dump(
            {
                "vectorizer": vectorizer,
                "tfidf_matrix": tfidf_matrix,
                "tf_docs": tf_docs,
                "df_counts": df_counts,
                "doc_lens": doc_lens,
                "avgdl": avgdl,
            },
            f,
        )

    valid_ids = [rec["id"] for rec in all_records]
    manifest = IndexManifest(
        n_tickets=len(kb_records),
        n_module_notes=len(module_records),
        n_technical_records=len(technical_records),
        valid_source_ids=valid_ids,
    )
    (index_dir / "manifest.json").write_text(
        json.dumps(
            {
                "n_tickets": manifest.n_tickets,
                "n_module_notes": manifest.n_module_notes,
                "n_technical_records": manifest.n_technical_records,
                "valid_source_ids": manifest.valid_source_ids,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    return manifest
