"""End-to-end single-ticket orchestrator with R8 telemetry and manual-escalation fallback."""

from __future__ import annotations

import time
from typing import Any

from solution.config import AppConfig
from solution.pipeline.confidence import compute_confidence
from solution.pipeline.decisions import (
    assess_clarity,
    classify_module,
    decide_solvability,
    decide_technical_team,
)
from solution.pipeline.synthesizer import select_citations, synthesize_solution
from solution.retrieval.retriever import KnowledgeBaseRetriever
from solution.schemas import (
    Classification,
    Clarity,
    Prediction,
    SolvableByAI,
    Telemetry,
    TicketInput,
    VisibilityType,
    build_manual_fallback_prediction,
)
from solution.security.sanitizer import detect_injection_signals


def compute_cost_usd(cfg: AppConfig, input_tokens: int, output_tokens: int) -> float:
    """Calculate USD cost from token counts and configured per-1M rates (0.0 for local/offline)."""
    if not cfg.llm_enabled:
        return 0.0
    in_cost = (input_tokens / 1_000_000.0) * cfg.llm_input_cost_per_1m
    out_cost = (output_tokens / 1_000_000.0) * cfg.llm_output_cost_per_1m
    return round(in_cost + out_cost, 6)


def process_ticket(
    raw_ticket: dict[str, Any],
    retriever: KnowledgeBaseRetriever,
    cfg: AppConfig,
) -> Prediction:
    """Process one ticket end-to-end; never raises, always returns a valid Prediction."""
    t0 = time.perf_counter()
    ticket_id = str(raw_ticket.get("ticket_id") or "T-0000")

    try:
        ticket = TicketInput.model_validate(raw_ticket)
        ticket_id = ticket.ticket_id

        retrieved = retriever.retrieve(
            subject=ticket.subject,
            description=ticket.description,
            attachments_text=ticket.attachments_text,
            top_k=5,
        )

        solvable, solv_conf, solv_reason = decide_solvability(ticket, retrieved)
        module = classify_module(ticket, retrieved)
        is_clear, missing_info, suggested_rewrite = assess_clarity(
            ticket, retrieved, module, solvable
        )
        requires_tech = decide_technical_team(ticket, retrieved, solvable)

        citations, similar_ids = select_citations(retriever, retrieved)
        solution, tech_solution, in_tok, out_tok = synthesize_solution(
            cfg=cfg,
            retriever=retriever,
            ticket=ticket,
            module=module,
            solvable=solvable,
            is_clear=is_clear,
            missing_info=missing_info,
            requires_technical_team=requires_tech,
            retrieved=retrieved,
        )

        visibility: VisibilityType
        if not solvable:
            visibility = "manual"
        elif requires_tech:
            visibility = "technical_restricted"
        else:
            visibility = "direct"

        confidence = compute_confidence(
            solvable=solvable,
            is_clear=is_clear,
            retrieved=retrieved,
            has_valid_citations=len(citations) > 0,
        )

        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        cost_usd = compute_cost_usd(cfg, in_tok, out_tok)
        injection_hits = detect_injection_signals(
            f"{ticket.subject} {ticket.description} {ticket.attachments_text or ''}"
        )

        return Prediction(
            ticket_id=ticket.ticket_id,
            solvable_by_ai=SolvableByAI(
                value=solvable,
                confidence=round(solv_conf, 4),
                reason=solv_reason,
            ),
            clarity=Clarity(
                is_clear=is_clear,
                missing_information=missing_info,
                suggested_rewrite=suggested_rewrite,
            ),
            classification=Classification(module=module),
            requires_technical_team=requires_tech,
            visibility=visibility,
            solution=solution,
            technical_solution=tech_solution,
            citations=citations,
            similar_ticket_ids=similar_ids,
            confidence=confidence,
            telemetry=Telemetry(
                latency_ms=latency_ms,
                input_tokens=in_tok,
                output_tokens=out_tok,
                cost_usd=cost_usd,
                model=cfg.llm_model,
            ),
            debug={
                "retrieval_top_ids": [r.source_id for r in retrieved],
                "injection_signals_detected": injection_hits,
            },
        )
    except Exception as exc:
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return build_manual_fallback_prediction(
            ticket_id=ticket_id,
            reason=f"Processing failed ({type(exc).__name__}); escalated for manual review.",
            latency_ms=latency_ms,
            model_name=cfg.llm_model,
        )
