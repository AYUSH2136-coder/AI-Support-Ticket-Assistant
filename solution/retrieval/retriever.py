"""Hybrid retriever (exact error-code/config-key + TF-IDF + BM25) with strict isolation."""

from __future__ import annotations

import json
import math
import pickle
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

from solution.retrieval.indexer import tokenize

_ERROR_CODE_RE = re.compile(r"\b[A-Z]{2,5}-[A-Z0-9]{2,8}(?:-[0-9]{2,5})?\b")
_CONFIG_KEY_RE = re.compile(r"\b[A-Z][A-Z0-9]{1,}(?:_[A-Z0-9]{2,})+\b")


@dataclass(frozen=True)
class RetrievalResult:
    """Client-safe retrieved knowledge-base item."""

    source_id: str
    source_type: str
    relevance: float
    module: str
    title: str
    safe_text: str
    safe_steps: list[str]
    quote: str | None
    matched_codes: list[str]
    resolved_by_role: str
    has_technical_evidence: bool


def extract_codes(text: str) -> list[str]:
    """Extract normalized uppercase error codes and config keys from text."""
    upper = text.upper()
    codes = _ERROR_CODE_RE.findall(upper) + _CONFIG_KEY_RE.findall(upper)
    seen: set[str] = set()
    unique: list[str] = []
    for c in codes:
        if c not in seen:
            seen.add(c)
            unique.append(c)
    return unique


class KnowledgeBaseRetriever:
    """Retrieves relevant past tickets and module notes without exposing developer-only text."""

    def __init__(self, index_dir: Path) -> None:
        self.index_dir = index_dir
        manifest_path = index_dir / "manifest.json"
        if not manifest_path.exists():
            raise FileNotFoundError(
                f"Index not found at {index_dir}. Run `python -m solution index --tickets data/tickets/past_tickets.json` first."
            )

        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.valid_source_ids: set[str] = set(manifest.get("valid_source_ids", []))
        self._records: list[dict[str, Any]] = json.loads(
            (index_dir / "kb_records.json").read_text(encoding="utf-8")
        )
        self._code_lookup: dict[str, list[str]] = json.loads(
            (index_dir / "code_lookup.json").read_text(encoding="utf-8")
        )
        self._technical_records: dict[str, dict[str, Any]] = json.loads(
            (index_dir / "technical_records.json").read_text(encoding="utf-8")
        )
        with (index_dir / "lexical_index.pkl").open("rb") as f:
            lex = pickle.load(f)

        self._vectorizer = lex["vectorizer"]
        self._tfidf_matrix = lex["tfidf_matrix"]
        self._tf_docs: list[dict[str, int]] = lex["tf_docs"]
        self._df_counts: dict[str, int] = lex["df_counts"]
        self._doc_lens: np.ndarray = lex["doc_lens"]
        self._avgdl: float = float(lex["avgdl"]) or 1.0
        self._id_to_idx = {rec["id"]: i for i, rec in enumerate(self._records)}

    def is_valid_source_id(self, source_id: str) -> bool:
        """Verify that a cited source ID actually exists in the indexed knowledge base."""
        return source_id in self.valid_source_ids

    def _bm25_scores(self, query_tokens: list[str], k1: float = 1.5, b: float = 0.75) -> np.ndarray:
        n_docs = len(self._records)
        scores = np.zeros(n_docs, dtype=float)
        if n_docs == 0 or not query_tokens:
            return scores

        unique_q = set(query_tokens)
        for tok in unique_q:
            df = self._df_counts.get(tok, 0)
            if df == 0:
                continue
            idf = math.log(1.0 + (n_docs - df + 0.5) / (df + 0.5))
            for idx, tf_map in enumerate(self._tf_docs):
                tf = tf_map.get(tok, 0)
                if tf == 0:
                    continue
                dl = self._doc_lens[idx]
                denom = tf + k1 * (1.0 - b + b * (dl / self._avgdl))
                scores[idx] += idf * ((tf * (k1 + 1.0)) / denom)

        max_s = float(scores.max()) if scores.size else 0.0
        if max_s > 0.0:
            scores = scores / max_s
        return scores

    def retrieve(
        self,
        subject: str = "",
        description: str = "",
        attachments_text: str | None = None,
        top_k: int = 5,
    ) -> list[RetrievalResult]:
        """Return top-k client-safe KB matches ranked by exact code + TF-IDF + BM25."""
        query = " ".join(
            part.strip()
            for part in (subject or "", description or "", attachments_text or "")
            if part and part.strip()
        )
        if not query or not self._records:
            return []

        query_tokens = tokenize(query)
        if not query_tokens:
            return []

        # 1. TF-IDF cosine similarity
        if self._tfidf_matrix is not None:
            q_vec = self._vectorizer.transform([query])
            tfidf_scores = cosine_similarity(q_vec, self._tfidf_matrix).ravel()
        else:
            tfidf_scores = np.zeros(len(self._records), dtype=float)

        # 2. BM25 normalized score
        bm25_scores = self._bm25_scores(query_tokens)

        # 3. Exact error-code / config-key matching
        query_codes = extract_codes(query)
        code_scores = np.zeros(len(self._records), dtype=float)
        matched_codes_by_idx: dict[int, list[str]] = {}
        for code in query_codes:
            for tid in self._code_lookup.get(code, []):
                idx = self._id_to_idx.get(tid)
                if idx is not None:
                    code_scores[idx] = min(1.0, code_scores[idx] + 0.65)
                    matched_codes_by_idx.setdefault(idx, []).append(code)

        # Convex combination (weights sum to 1.0) so scores are naturally in [0, 1]
        # without clipping distortion.
        combined = 0.50 * code_scores + 0.30 * tfidf_scores + 0.20 * bm25_scores
        ranked_indices = np.argsort(-combined)

        results: list[RetrievalResult] = []
        for idx in ranked_indices:
            score = float(combined[idx])
            if score <= 0.02:
                continue
            rec = self._records[idx]
            sid = rec["id"]
            if not self.is_valid_source_id(sid):
                continue

            safe_text = rec.get("safe_text", "")
            matched = matched_codes_by_idx.get(int(idx), [])
            quote: str | None = None
            if matched:
                quote = f"Matched code(s): {', '.join(matched)}"
            elif safe_text:
                quote = safe_text[:200].strip()

            results.append(
                RetrievalResult(
                    source_id=sid,
                    source_type=rec["source_type"],
                    relevance=round(score, 4),
                    module=rec.get("module", "other"),
                    title=rec.get("title", ""),
                    safe_text=safe_text,
                    safe_steps=list(rec.get("safe_steps", [])),
                    quote=quote,
                    matched_codes=matched,
                    resolved_by_role=rec.get("resolved_by_role", "support"),
                    has_technical_evidence=bool(rec.get("has_technical_evidence", False)),
                )
            )
            if len(results) >= top_k:
                break
        return results

    def get_technical_evidence(
        self,
        source_ids: list[str],
        *,
        authorized: bool = False,
    ) -> dict[str, dict[str, Any]]:
        """Protected accessor for developer-only evidence. Requires explicit authorization."""
        if not authorized:
            raise PermissionError("Unauthorized access to technical evidence store.")
        return {
            sid: self._technical_records[sid]
            for sid in source_ids
            if sid in self._technical_records
        }
