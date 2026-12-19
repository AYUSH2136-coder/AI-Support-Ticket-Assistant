"""Developer-fix isolation helpers for ingestion and retrieval."""

from __future__ import annotations

import re
from typing import Any

# Matches "Assigned developer only: ..." up to the true sentence-ending period
# (avoiding splitting on version numbers like HF-9.2.6-031).
_DEV_ONLY_SENTENCE_RE = re.compile(
    r"Assigned developer only:\s*.*?(?:\.(?=\s+[A-Z]|$)|$)",
    flags=re.IGNORECASE,
)


def split_ticket_solutions(ticket: dict[str, Any]) -> tuple[str, list[str], dict[str, Any] | None]:
    """Separate client-safe guidance from developer-only technical instructions.

    Returns:
        (safe_summary, safe_steps, technical_evidence_or_none)
    """
    raw_solution = str(ticket.get("solution") or "").strip()
    raw_steps = [str(s).strip() for s in (ticket.get("resolution_steps") or []) if str(s).strip()]
    role = str(ticket.get("resolved_by_role") or "").strip().lower()
    root_cause = str(ticket.get("root_cause") or "").strip()

    dev_matches = _DEV_ONLY_SENTENCE_RE.findall(raw_solution)
    has_dev_marker = bool(dev_matches) or role == "developer"

    if not has_dev_marker:
        return raw_solution, raw_steps, None

    # Strip all "Assigned developer only: ..." clauses from client/support-visible text.
    safe_text = _DEV_ONLY_SENTENCE_RE.sub("", raw_solution)
    safe_text = re.sub(r"\s{2,}", " ", safe_text).strip()
    if not safe_text:
        safe_text = "This issue requires investigation by the technical team."

    # Never expose developer resolution_steps (which contain DB locks, hotfixes, worker names)
    # in client-safe or support-safe steps.
    safe_steps: list[str] = []

    dev_instructions = " ".join(m.strip() for m in dev_matches).strip()
    if dev_instructions.lower().startswith("assigned developer only:"):
        dev_instructions = dev_instructions[len("assigned developer only:"):].strip()

    technical_evidence = {
        "root_cause": root_cause,
        "developer_instructions": dev_instructions,
        "technical_steps": raw_steps,
    }
    return safe_text, safe_steps, technical_evidence
