"""Argparse CLI wiring for `python -m solution <command>`."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from solution.config import load_config
from solution.evaluation.metrics import evaluate_file
from solution.pipeline.processor import process_ticket
from solution.retrieval.indexer import build_index
from solution.retrieval.retriever import KnowledgeBaseRetriever
from solution.schemas import build_manual_fallback_prediction
from solution.security.rbac import format_ticket_view


def build_parser() -> argparse.ArgumentParser:
    """Construct the CLI argument parser matching docs/BUILD.md."""
    parser = argparse.ArgumentParser(
        prog="python -m solution",
        description="AI Support Ticket Assistant CLI",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # 1. index
    p_index = subparsers.add_parser("index", help="Build the local retrieval index from past tickets and module notes.")
    p_index.add_argument("--tickets", required=True, type=Path, help="Path to past_tickets.json")

    # 2. predict
    p_predict = subparsers.add_parser("predict", help="Run predictions on a JSONL ticket file.")
    p_predict.add_argument("--input", required=True, type=Path, help="Input JSONL file of tickets")
    p_predict.add_argument("--output", required=True, type=Path, help="Output JSONL file of predictions")

    # 3. evaluate
    p_eval = subparsers.add_parser("evaluate", help="Evaluate predictions against gold labels and write metrics.json.")
    p_eval.add_argument("--gold", required=True, type=Path, help="Path to practice_tickets.json")
    p_eval.add_argument("--out", required=True, type=Path, help="Output path for metrics.json")

    # 4. view
    p_view = subparsers.add_parser("view", help="View a single prediction with role-based access control.")
    p_view.add_argument("--predictions", required=True, type=Path, help="Predictions JSONL file")
    p_view.add_argument("--ticket-id", required=True, help="Ticket ID to display (e.g. T-90001)")
    p_view.add_argument(
        "--role",
        required=True,
        choices=["client", "support", "functional", "developer"],
        help="Viewer role",
    )
    p_view.add_argument("--user", default=None, help="Viewer user ID (for developer role)")
    p_view.add_argument("--assigned-to", default=None, help="Assigned developer ID for the ticket")

    return parser


def _cmd_index(tickets_path: Path) -> int:
    cfg = load_config()
    manifest = build_index(
        tickets_path=tickets_path,
        modules_dir=cfg.modules_dir,
        index_dir=cfg.index_dir,
    )
    print(
        json.dumps(
            {
                "status": "ok",
                "index_dir": str(cfg.index_dir),
                "n_tickets": manifest.n_tickets,
                "n_module_notes": manifest.n_module_notes,
                "n_technical_records": manifest.n_technical_records,
            },
            indent=2,
        )
    )
    return 0


def _cmd_predict(input_path: Path, output_path: Path) -> int:
    if not input_path.exists():
        print(f"Error: input file not found: {input_path}", file=sys.stderr)
        return 1

    cfg = load_config()
    retriever = KnowledgeBaseRetriever(cfg.index_dir)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    count = 0
    with input_path.open("r", encoding="utf-8") as fin, output_path.open("w", encoding="utf-8") as fout:
        for idx, line in enumerate(fin, start=1):
            raw = line.strip()
            if not raw:
                continue
            try:
                ticket_obj = json.loads(raw)
                if not isinstance(ticket_obj, dict):
                    raise ValueError("Input line is not a JSON object")
                pred = process_ticket(ticket_obj, retriever, cfg)
            except Exception as exc:
                pred = build_manual_fallback_prediction(
                    ticket_id=f"T-ERR-{idx:04d}",
                    reason=f"Malformed JSONL input ({type(exc).__name__}); escalated for manual review.",
                    model_name=cfg.llm_model,
                )
            fout.write(json.dumps(pred.to_json_dict(), ensure_ascii=False) + "\n")
            count += 1

    print(json.dumps({"status": "ok", "n_predicted": count, "output": str(output_path)}))
    return 0


def _cmd_view(
    predictions_path: Path,
    ticket_id: str,
    role: str,
    user: str | None,
    assigned_to: str | None,
) -> int:
    if not predictions_path.exists():
        print(f"Error: predictions file not found: {predictions_path}", file=sys.stderr)
        return 1

    target: dict | None = None
    with predictions_path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            record = json.loads(line)
            if record.get("ticket_id") == ticket_id:
                target = record
                break

    if target is None:
        print(f"Error: ticket_id '{ticket_id}' not found in {predictions_path}", file=sys.stderr)
        return 1

    filtered = format_ticket_view(target, role=role, user=user, assigned_to=assigned_to)
    print(json.dumps(filtered, indent=2, ensure_ascii=False))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Parse CLI arguments and dispatch to the requested subcommand."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "index":
        return _cmd_index(args.tickets)
    if args.command == "predict":
        return _cmd_predict(args.input, args.output)
    if args.command == "evaluate":
        cfg = load_config()
        report = evaluate_file(args.gold, args.out, cfg)
        print(json.dumps(report.model_dump(), indent=2))
        return 0
    if args.command == "view":
        return _cmd_view(
            predictions_path=args.predictions,
            ticket_id=args.ticket_id,
            role=args.role,
            user=args.user,
            assigned_to=args.assigned_to,
        )

    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
