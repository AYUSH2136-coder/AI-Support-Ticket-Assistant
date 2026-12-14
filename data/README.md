# The data

All data is synthetic or anonymised. Modules: `finance`, `inventory`, `sales`, `procurement`, `hr_payroll`.

Our **knowledge base** has two parts: the module notes (section 1) and the past tickets with their solutions (section 2).

## 1. Module notes: `modules/<module>.txt`

One plain-text file per module. They are rough notes written by our support team, **not** official documentation: informal, in no fixed format, and sometimes unsure or incomplete ("not sure", "ask functional"). They explain what each module does, its main flows, and the problems we usually see. **Read these first**: about 30 minutes. You can use them as a knowledge source and cite them. Their IDs are `MOD-FINANCE`, `MOD-INVENTORY`, `MOD-SALES`, `MOD-PROCUREMENT` and `MOD-HR_PAYROLL`.

## 2. Past tickets (the knowledge base): `tickets/past_tickets.json`

These are the knowledge base your system searches and cites. Our past tickets, each with the full solution that fixed it. One JSON list, one object per ticket. Cite them by `ticket_id`. The tickets cover the five modules and also some that are **not** normal support problems (for example training, hardware, licence questions and new project requests).

| Field | Meaning |
|---|---|
| `ticket_id`, `created_at`, `client_id`, `priority`, `module`, `subject`, `description`, `attachments_text` | The original ticket (same fields as a new ticket, see `schema/ticket_input.schema.json`). `module` is the module the client picked on the portal. It can be correct, wrong or empty, so do not trust it. |
| `root_cause` | Root cause: why the problem happened |
| `solution` | The full written solution: what the problem was, what to do, who does it, and what to avoid |
| `resolution_steps` | The same fix as a list of steps, with menu paths, roles and settings |
| `error_codes` | Error codes seen in this ticket (may be empty) |
| `config_keys` | System settings involved (may be empty) |
| `resolved_by_role` | Who fixed it: `functional`, `support` or `developer` |
| `time_to_resolve_hours` | How long it took |

Tip: `error_codes` and `config_keys` are useful links if you want to build a knowledge graph.


## 3. Practice tickets: `tickets/practice_tickets.json`

A small practice exam: tickets with the correct answers, for testing your system. These are **not** in `past_tickets.json`, so do not add them to your knowledge base. Otherwise your numbers will look better than they are. **Compute `submission/metrics.json` on this file.** Each item is:

```json
{"input": { ...a ticket, same fields as a new ticket... },
 "gold":  { ...the correct answers... }}
```

| `gold` field | Meaning |
|---|---|
| `solvable_by_ai` | true or false. True means this is a normal support problem the assistant should try to handle. It does **not** mean our data has the answer. A real problem we have no answer for is still true. Things like training or new features are false. |
| `is_clear` | true or false |
| `module` | The correct module |
| `requires_technical_team` | true if a developer is needed |
| `relevant_source_ids` | Knowledge-base sources a good answer would use: past ticket IDs and/or module note IDs (may be empty) |
| `reference_solution` | A short correct answer written by our support team |

Your `evaluate` command must ignore any other fields it finds in `gold`.

## 4. Schemas: `schema/`

These describe the exact JSON formats. Your output must follow `prediction.schema.json` and `metrics.schema.json`. Full examples are in `../examples/`.
