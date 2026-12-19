"""Application-level RBAC enforcing R5 (developer fixes are private)."""

from __future__ import annotations

from typing import Any

ALLOWED_ROLES = {"client", "support", "functional", "developer"}


def authorize_technical_access(
    role: str,
    user: str | None = None,
    assigned_to: str | None = None,
) -> bool:
    """Deny-by-default check: only the developer assigned to the ticket may see technical_solution."""
    if role != "developer":
        return False
    if not user or not user.strip():
        return False
    if not assigned_to or not assigned_to.strip():
        return False
    return user.strip() == assigned_to.strip()


def format_ticket_view(
    prediction: dict[str, Any],
    role: str,
    user: str | None = None,
    assigned_to: str | None = None,
) -> dict[str, Any]:
    """Filter a prediction record to only the fields permitted for the CLI-provided viewer role."""
    if role not in ALLOWED_ROLES:
        raise ValueError(f"Invalid role {role!r}; must be one of {sorted(ALLOWED_ROLES)}")

    requires_tech = bool(prediction.get("requires_technical_team", False))
    solution = prediction.get("solution")

    base_view: dict[str, Any] = {
        "ticket_id": prediction.get("ticket_id"),
        "viewer_role": role,
        "classification": prediction.get("classification"),
        "clarity": prediction.get("clarity"),
        "solvable_by_ai": prediction.get("solvable_by_ai"),
        "visibility": prediction.get("visibility"),
        "solution": solution,
        "citations": prediction.get("citations", []),
        "confidence": prediction.get("confidence"),
        "telemetry": prediction.get("telemetry"),
    }

    if role == "client":
        base_view["escalation_notice"] = (
            "This ticket has been escalated to the technical team."
            if requires_tech
            else None
        )
        return base_view

    # support, functional, and unassigned developer see non-technical escalation info only
    is_assigned_dev = authorize_technical_access(role=role, user=user, assigned_to=assigned_to)
    base_view["requires_technical_team"] = requires_tech
    if requires_tech:
        summary_text = solution.get("summary") if isinstance(solution, dict) else None
        base_view["technical_summary"] = (
            f"Ticket requires technical team intervention. {summary_text}".strip()
            if summary_text
            else "Ticket requires technical team intervention."
        )
    else:
        base_view["technical_summary"] = None

    if is_assigned_dev:
        base_view["technical_solution"] = prediction.get("technical_solution")

    return base_view
