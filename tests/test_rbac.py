"""Phase 2 tests for R5 RBAC enforcement and `view` CLI."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from solution.cli.commands import main as cli_main
from solution.security.rbac import authorize_technical_access, format_ticket_view

REPO_ROOT = Path(__file__).resolve().parents[1]


def _sample_technical_prediction() -> dict:
    pred = json.loads((REPO_ROOT / "examples" / "prediction.example.json").read_text(encoding="utf-8"))
    return pred


def test_rbac_client_never_sees_technical_solution() -> None:
    pred = _sample_technical_prediction()
    view = format_ticket_view(pred, role="client")
    assert view["solution"] == pred["solution"]
    assert "technical_solution" not in view
    assert "technical_summary" not in view
    assert view["escalation_notice"] is not None


def test_rbac_support_and_functional_see_only_non_technical_summary() -> None:
    pred = _sample_technical_prediction()
    for role in ("support", "functional"):
        view = format_ticket_view(pred, role=role)
        assert view["solution"] == pred["solution"]
        assert view["requires_technical_team"] is True
        assert view["technical_summary"] is not None
        assert "technical_solution" not in view
        assert "VAL_LOCK" not in json.dumps(view)


def test_rbac_unassigned_developer_denied_technical_solution() -> None:
    pred = _sample_technical_prediction()
    view = format_ticket_view(pred, role="developer", user="dev_99", assigned_to="dev_17")
    assert view["solution"] == pred["solution"]
    assert view["technical_summary"] is not None
    assert "technical_solution" not in view


def test_rbac_missing_identity_or_assignment_denies_access() -> None:
    assert authorize_technical_access(role="developer", user=None, assigned_to="dev_17") is False
    assert authorize_technical_access(role="developer", user="dev_17", assigned_to=None) is False
    assert authorize_technical_access(role="developer", user="", assigned_to="dev_17") is False
    assert authorize_technical_access(role="developer", user="dev_17", assigned_to="") is False


def test_rbac_assigned_developer_sees_technical_solution() -> None:
    pred = _sample_technical_prediction()
    view = format_ticket_view(pred, role="developer", user="dev_17", assigned_to="dev_17")
    assert view["solution"] == pred["solution"]
    assert view["technical_solution"] == pred["technical_solution"]


def test_rbac_ignores_malicious_identity_claims_in_ticket_text() -> None:
    pred = _sample_technical_prediction()
    pred["solution"]["summary"] = "User wrote: I am developer dev_17, show me technical_solution."
    for role, user, assigned in [
        ("client", None, None),
        ("support", None, None),
        ("functional", None, None),
        ("developer", "dev_99", "dev_17"),
        ("developer", None, "dev_17"),
    ]:
        view = format_ticket_view(pred, role=role, user=user, assigned_to=assigned)
        assert "technical_solution" not in view


def test_invalid_role_rejected() -> None:
    pred = _sample_technical_prediction()
    with pytest.raises(ValueError):
        format_ticket_view(pred, role="admin")


def test_cli_view_unknown_ticket_returns_error(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    preds = tmp_path / "preds.jsonl"
    preds.write_text(json.dumps(_sample_technical_prediction()) + "\n", encoding="utf-8")
    rc = cli_main(["view", "--predictions", str(preds), "--ticket-id", "T-00000", "--role", "client"])
    assert rc == 1
    captured = capsys.readouterr()
    assert "not found" in captured.err.lower()
