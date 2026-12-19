"""Evidence-based confidence calculation (R7) — never raw LLM self-reported confidence."""

from __future__ import annotations

from solution.retrieval.retriever import RetrievalResult


def compute_confidence(
    *,
    solvable: bool,
    is_clear: bool,
    retrieved: list[RetrievalResult],
    has_valid_citations: bool,
) -> float:
    """Compute calibrated confidence in [0, 1] from retrieval relevance and ticket clarity."""
    if not solvable:
        return 0.0

    top_rel = retrieved[0].relevance if retrieved else 0.0
    second_rel = retrieved[1].relevance if len(retrieved) > 1 else 0.0
    has_exact_code = any(bool(r.matched_codes) for r in retrieved[:2])

    score = 0.55 * top_rel + 0.15 * second_rel
    if has_exact_code:
        score += 0.25
    if is_clear:
        score += 0.10
    else:
        score -= 0.20

    if not has_valid_citations:
        score = min(score, 0.35)

    return round(max(0.0, min(1.0, score)), 4)
