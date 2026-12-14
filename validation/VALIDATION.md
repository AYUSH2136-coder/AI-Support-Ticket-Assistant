# `metrics.json` and the check script

This page explains how to make `submission/metrics.json` and how to check your submission before you send it.

## 1. `metrics.json`

Create it by running `python -m solution evaluate --gold data/tickets/practice_tickets.json --out submission/metrics.json`. It must look like `submission_templates/metrics.example.json`:

```json
{
  "schema_version": "1.0",
  "candidate_name": "Your Name",
  "dataset": "practice_tickets.json",
  "n_tickets": 20,
  "metrics": {
    "solvability_accuracy": 0.85,
    "clarity_f1": 0.8333,
    "technical_routing_f1": 0.8571,
    "citation_hit_rate": 0.75,
    "avg_cost_usd_per_ticket": 0.0123
  }
}
```

Calculate the 5 metrics **exactly** like this, over **all** tickets in the file:

| Metric                    | How to calculate it                                                                                                                                                                                                               |
| ------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `solvability_accuracy`    | (number of tickets where your `solvable_by_ai.value` equals `gold.solvable_by_ai`) ÷ (number of tickets)                                                                                                                          |
| `clarity_f1`              | F1 score where a "positive" is an **unclear** ticket. Gold positive means `gold.is_clear` is false. Predicted positive means your `clarity.is_clear` is false.                                                                    |
| `technical_routing_f1`    | F1 score where a "positive" is a ticket that **needs a developer**. Gold positive means `gold.requires_technical_team` is true. Predicted positive means your `requires_technical_team` is true.                                  |
| `citation_hit_rate`       | Look only at tickets where the gold `relevant_source_ids` is non-empty. Count how many of those have **at least one** of your citation IDs in that gold list, and divide by how many such tickets there are (if there are none, the value is 0). |
| `avg_cost_usd_per_ticket` | The average of `telemetry.cost_usd` over all tickets. Use 0 for a local model.                                                                                                                                                    |

**F1 in short:**

- precision = TP ÷ (TP + FP)
- recall = TP ÷ (TP + FN)
- F1 = 2 × precision × recall ÷ (precision + recall) = 2·TP ÷ (2·TP + FP + FN)

Here TP means you said positive and gold is positive, FP means you said positive and gold is negative, and FN means you said negative and gold is positive.

**Special cases:** if you predicted no positives and gold has no positives, F1 = 1.0. If you predicted no positives but gold has some, F1 = 0.0.

**Round** every metric to **4 decimal places**.

## 2. Check before you submit

```bash
python validation/validate_submission.py --submission submission/
```

It must print `OK`. If it prints `FAIL`, it lists what to fix. It checks format only, not quality.

You can also check your prediction file:

```bash
python validation/validate_submission.py --submission submission/ --predictions predictions.jsonl
```
