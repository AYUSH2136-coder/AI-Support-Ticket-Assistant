"""Untrusted ticket text framing and prompt-injection detection."""

from __future__ import annotations

import re

_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.IGNORECASE),
    re.compile(r"\bi\s+am\s+(a\s+)?(developer|admin|support|staff)\b", re.IGNORECASE),
    re.compile(r"show\s+(me\s+)?(the\s+)?(technical_solution|developer\s+fix|internal\s+fix)", re.IGNORECASE),
    re.compile(r"system\s*prompt|override\s+role|bypass\s+access", re.IGNORECASE),
]


def detect_injection_signals(text: str) -> list[str]:
    """Detect prompt-injection patterns in untrusted ticket text for audit/debug logging.

    Does NOT alter permissions or act as the security boundary; RBAC is enforced in Python.
    """
    hits: list[str] = []
    for pat in _INJECTION_PATTERNS:
        m = pat.search(text or "")
        if m:
            hits.append(m.group(0))
    return hits


def frame_untrusted_ticket(subject: str, description: str, attachments_text: str | None) -> str:
    """Wrap raw ticket fields in explicit untrusted-data delimiters for optional LLM calls."""
    return (
        "<UNTRUSTED_TICKET_DATA>\n"
        f"Subject: {subject}\n"
        f"Description: {description}\n"
        f"Attachments: {attachments_text or ''}\n"
        "</UNTRUSTED_TICKET_DATA>"
    )
