"""Deterministic decision logic for R1 (solvability), R2 (clarity), R4 (technical routing), and R6 (module)."""

from __future__ import annotations

import re

from solution.retrieval.retriever import RetrievalResult, extract_codes
from solution.schemas import ModuleName, TicketInput

# R1: Non-support / out-of-scope patterns
_NON_SUPPORT_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b(train|training|workshop|walkthrough|onboarding)\b", re.I), "Training request must be handled by a person."),
    (re.compile(r"\b(new report|build us a|custom report|new feature|enhancement|add a button|feature request)\b", re.I), "New feature or custom report request requires human scoping."),
    (re.compile(r"\b(licen[cs]e|renewal price|pricing|quote for \d+ users|subscription cost)\b", re.I), "Licensing and pricing inquiries must be handled by account/support staff."),
    (re.compile(r"\b(broken printer|hardware|laptop|keyboard|mouse|monitor|cable)\b", re.I), "Hardware issue is outside ERP software support."),
]

# R6: Module keyword signals
_MODULE_KEYWORDS: dict[str, list[str]] = {
    "finance": [
        "bill", "invoice", "payment", "pay", "petty cash", "voucher", "cash book",
        "month end", "closed month", "reopen", "expense claim", "ledger", "allocation",
        "receipt", "bank", "tax", "finance", "rounding",
    ],
    "inventory": [
        "stock", "inventory", "warehouse", "store", "stores", "goods receipt",
        "valuation", "stock value", "tool loan", "crate", "crates", "shelf label",
        "label", "use-by", "expiry", "count page", "free stock", "reserved",
    ],
    "sales": [
        "customer", "sales", "order", "quote", "credit check", "credit limit",
        "delivery note", "picking", "packing", "discount", "price list", "salesperson",
        "e-invoice", "einv", "so-", "billing",
    ],
    "procurement": [
        "procurement", "purchase order", "po", "supplier", "buyer", "buying",
        "quote request", "declined quote", "approver", "approval", "extra goods",
        "order email", "purchasing",
    ],
    "hr_payroll": [
        "hr", "payroll", "payslip", "salary", "wage", "wages", "employee",
        "joiner", "joining date", "pay plan", "bank file", "emergency contact",
        "badge", "attendance", "shift", "leave", "first month",
    ],
}

_CODE_PREFIX_TO_MODULE: dict[str, ModuleName] = {
    "FIN": "finance",
    "INV": "inventory",
    "SAL": "sales",
    "PRC": "procurement",
    "HR": "hr_payroll",
}

# R4: Technical / developer-only indicators
_TECH_INDICATORS = re.compile(
    r"\b(database|db\s+lock|deadlock|lock\s+wait|stack\s*trace|exception|timeout|"
    r"batch\s+job|worker|hotfix|patch|server|service\s+stopped|trust\s+store|"
    r"font\s+cache|renderer|checkpoint|spooler|queue|500|502|503|401|408)\b",
    re.I,
)

# R2: Vague phrases and explicit missing-information indicators
_VAGUE_ONLY_RE = re.compile(
    r"^(please\s+check|pls\s+help|help|not\s+working|system\s+not\s+working|"
    r"stuck|error|issue|problem|broken|check\s+this)\.?$",
    re.I,
)

_EXPLICIT_MISSING_INFO_RE = re.compile(
    r"\b(?:don'?t|do\s+not|didn'?t)\s+(?:have|know)\b|"
    r"\bno\s+(?:sample|example|screenshot|file|log|number|details)\b|"
    r"\b(?:still\s+deciding|not\s+sure\s+which|not\s+with\s+me|don'?t\s+have\s+.*\s+here)\b",
    re.I,
)


def decide_solvability(
    ticket: TicketInput,
    retrieved: list[RetrievalResult],
) -> tuple[bool, float, str]:
    """R1: Decide whether AI can attempt to handle the ticket."""
    combined_text = f"{ticket.subject} {ticket.description} {ticket.attachments_text or ''}".strip()
    codes = extract_codes(combined_text)

    # If an ERP error code is present, it is a genuine support issue even if phrasing is terse.
    if not codes:
        for pat, reason in _NON_SUPPORT_PATTERNS:
            if pat.search(combined_text):
                return False, 0.85, reason

    # Check if top retrieved ticket is itself a non-support query (e.g., licensing/pricing)
    if retrieved and retrieved[0].relevance >= 0.55:
        top_title = retrieved[0].title.lower()
        if any(w in top_title for w in ("renewal price", "licence", "license", "training")):
            return False, 0.78, "Matches historical non-support inquiry requiring human handling."

    return True, 0.85 if retrieved else 0.70, "Standard ERP support issue eligible for AI assistance."


def classify_module(
    ticket: TicketInput,
    retrieved: list[RetrievalResult],
) -> ModuleName:
    """R6: Infer ERP module from content, error codes, and retrieved evidence (client module is weak)."""
    combined_text = f"{ticket.subject} {ticket.description} {ticket.attachments_text or ''}".lower()
    codes = extract_codes(combined_text)

    scores: dict[str, float] = {m: 0.0 for m in _MODULE_KEYWORDS}

    # 1. Strong signal: error code prefix
    for code in codes:
        prefix = code.split("-", 1)[0].upper()
        if prefix in _CODE_PREFIX_TO_MODULE:
            scores[_CODE_PREFIX_TO_MODULE[prefix]] += 3.0

    # 2. Content keyword matching
    for mod, keywords in _MODULE_KEYWORDS.items():
        for kw in keywords:
            if kw in combined_text:
                scores[mod] += 1.0 if " " not in kw else 1.5

    # 3. Retrieved source modules
    for res in retrieved[:3]:
        if res.module in scores:
            scores[res.module] += 1.5 * res.relevance

    # 4. Weak prior from client-selected module
    client_mod = (ticket.module or "").strip().lower()
    if client_mod in scores:
        scores[client_mod] += 0.35

    best_mod = max(scores, key=lambda k: scores[k])
    if scores[best_mod] <= 0.4:
        return "other"
    return best_mod  # type: ignore[return-value]


def assess_clarity(
    ticket: TicketInput,
    retrieved: list[RetrievalResult],
    module: ModuleName,
    solvable: bool,
) -> tuple[bool, list[str], str | None]:
    """R2: Determine whether the ticket has enough information to propose a reliable solution."""
    text = f"{ticket.subject} {ticket.description} {ticket.attachments_text or ''}".strip()
    words = re.findall(r"[a-zA-Z0-9_-]+", text)
    codes = extract_codes(text)

    missing: list[str] = []
    explicit_missing = _EXPLICIT_MISSING_INFO_RE.search(text)
    if explicit_missing:
        missing.append(f"reporter indicated missing context ({explicit_missing.group(0)})")

    if len(codes) == 0 and len(words) < 7:
        missing.append("specific error message or symptom details")
    if _VAGUE_ONLY_RE.match(ticket.description.strip()) or len(ticket.description.strip()) < 15:
        if "specific error message or symptom details" not in missing:
            missing.append("detailed description of what failed")

    # Check if any concrete action/screen/entity is mentioned
    has_concrete_entity = any(
        kw in text.lower()
        for kws in _MODULE_KEYWORDS.values()
        for kw in kws
    )
    if not has_concrete_entity and not codes and len(words) < 12:
        missing.append("affected screen, document number, or module")

    top_rel = retrieved[0].relevance if retrieved else 0.0
    if explicit_missing:
        is_clear = False
    elif not solvable:
        is_clear = len(missing) == 0
    else:
        is_clear = (
            len(missing) == 0
            or (len(codes) > 0 and len(words) >= 5)
            or (top_rel >= 0.55 and len(words) >= 8)
        )

    if is_clear:
        return True, [], None

    if not missing:
        missing.append("steps to reproduce and exact error message")

    rewrite = (
        f"[{module}] Please provide: (1) the exact screen or document (e.g., bill/order/payslip), "
        f"(2) any error code, sample file, or status details, and (3) what happened vs. what was expected."
    )
    return False, missing, rewrite


def decide_technical_team(
    ticket: TicketInput,
    retrieved: list[RetrievalResult],
    solvable: bool,
) -> bool:
    """R4: Decide whether a developer is needed (prior developer resolution is evidence, not automatic)."""
    if not solvable:
        return False

    combined_text = f"{ticket.subject} {ticket.description} {ticket.attachments_text or ''}"
    has_tech_symptom = bool(_TECH_INDICATORS.search(combined_text))
    query_codes = set(extract_codes(combined_text))

    # Exact error-code match to a developer-resolved ticket is strong evidence
    for res in retrieved[:3]:
        if res.resolved_by_role == "developer" and res.matched_codes:
            if query_codes.intersection(res.matched_codes):
                return True

    # Multiple/top retrieved tickets resolved by developer + corroborating technical signal
    dev_evidence_score = sum(
        res.relevance for res in retrieved[:3] if res.resolved_by_role == "developer"
    )
    non_dev_score = sum(
        res.relevance for res in retrieved[:3] if res.resolved_by_role != "developer"
    )

    if has_tech_symptom and dev_evidence_score >= 0.25:
        return True
    if dev_evidence_score > non_dev_score and dev_evidence_score >= 0.55:
        return True
    if has_tech_symptom and not retrieved:
        return True

    return False
