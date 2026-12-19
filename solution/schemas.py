"""Pydantic data contracts matching data/schema/*.json."""

from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator

ModuleName = Literal["finance", "inventory", "sales", "procurement", "hr_payroll", "other"]
VisibilityType = Literal["direct", "technical_restricted", "manual"]
AudienceType = Literal["client", "functional", "support", "developer"]
ViewerRole = Literal["client", "support", "functional", "developer"]
PriorityType = Literal["P1", "P2", "P3", "P4"]


class TicketInput(BaseModel):
    """Schema for incoming support tickets (data/schema/ticket_input.schema.json)."""

    model_config = ConfigDict(extra="forbid")

    ticket_id: str = Field(pattern=r"^T-[0-9]{4,6}$")
    created_at: str
    client_id: str
    priority: PriorityType | None = None
    module: str | None = None
    subject: str
    description: str
    attachments_text: str | None = None


class SolvableByAI(BaseModel):
    """R1 decision block."""

    value: bool
    confidence: float = Field(ge=0.0, le=1.0)
    reason: str = Field(max_length=400)


class Clarity(BaseModel):
    """R2 clarity assessment."""

    is_clear: bool
    missing_information: list[str] = Field(default_factory=list)
    suggested_rewrite: str | None = None

    @model_validator(mode="after")
    def _validate_rewrite_when_unclear(self) -> "Clarity":
        if not self.is_clear and not self.suggested_rewrite:
            raise ValueError("suggested_rewrite must be non-null when is_clear is false")
        return self


class Classification(BaseModel):
    """R6 module classification."""

    module: ModuleName


class Solution(BaseModel):
    """Client-safe and support-safe solution."""

    summary: str
    steps: list[str]
    audience: AudienceType


class TechnicalSolution(BaseModel):
    """Developer-only technical fix."""

    root_cause_hypothesis: str
    fix_steps: list[str]
    affected_components: list[str] = Field(default_factory=list)


class Citation(BaseModel):
    """R3 grounded knowledge-base citation."""

    source_type: Literal["ticket", "module_note"]
    id: str
    relevance: float = Field(ge=0.0, le=1.0)
    quote: str | None = Field(default=None, max_length=500)


class Telemetry(BaseModel):
    """R8 per-ticket telemetry."""

    latency_ms: float = Field(ge=0.0)
    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)
    cost_usd: float = Field(ge=0.0)
    model: str


class Prediction(BaseModel):
    """Full prediction output (data/schema/prediction.schema.json)."""

    ticket_id: str
    solvable_by_ai: SolvableByAI
    clarity: Clarity
    classification: Classification
    requires_technical_team: bool
    visibility: VisibilityType
    solution: Solution | None
    technical_solution: TechnicalSolution | None
    citations: list[Citation] = Field(default_factory=list)
    similar_ticket_ids: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0)
    telemetry: Telemetry
    debug: dict[str, Any] | None = None

    def to_json_dict(self) -> dict[str, Any]:
        """Serialize to a dict conforming strictly to prediction.schema.json."""
        data = self.model_dump(exclude_none=False)
        if data.get("debug") is None:
            data.pop("debug", None)
        return data


class MetricsValues(BaseModel):
    """Five required evaluation metrics rounded to 4 decimals."""

    model_config = ConfigDict(extra="forbid")

    solvability_accuracy: float = Field(ge=0.0, le=1.0)
    clarity_f1: float = Field(ge=0.0, le=1.0)
    technical_routing_f1: float = Field(ge=0.0, le=1.0)
    citation_hit_rate: float = Field(ge=0.0, le=1.0)
    avg_cost_usd_per_ticket: float = Field(ge=0.0)


class MetricsReport(BaseModel):
    """Schema for submission/metrics.json (data/schema/metrics.schema.json)."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["1.0"] = "1.0"
    candidate_name: str
    dataset: str
    n_tickets: int = Field(ge=1)
    metrics: MetricsValues


def build_manual_fallback_prediction(
    ticket_id: str,
    reason: str = "Automated processing failed; escalated for manual support review.",
    latency_ms: float = 0.0,
    model_name: str = "deterministic-baseline",
    module: ModuleName = "other",
) -> Prediction:
    """Create a schema-valid manual-escalation prediction for error recovery."""
    return Prediction(
        ticket_id=ticket_id,
        solvable_by_ai=SolvableByAI(value=False, confidence=0.0, reason=reason[:400]),
        clarity=Clarity(
            is_clear=False,
            missing_information=["manual review required"],
            suggested_rewrite="Ticket could not be processed automatically; please review raw ticket details.",
        ),
        classification=Classification(module=module),
        requires_technical_team=False,
        visibility="manual",
        solution=None,
        technical_solution=None,
        citations=[],
        similar_ticket_ids=[],
        confidence=0.0,
        telemetry=Telemetry(
            latency_ms=round(latency_ms, 2),
            input_tokens=0,
            output_tokens=0,
            cost_usd=0.0,
            model=model_name,
        ),
    )
