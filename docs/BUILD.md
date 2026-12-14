# Build guide

What your system must output, the commands it must support, and how to set it up.

## 1. Output format for each ticket

For each ticket, produce **one JSON object** in the format of `data/schema/prediction.schema.json`. See `examples/prediction.example.json` for a full example.

This is only the **output format**. How you produce each field is your design.

| Field                     | Meaning                                                                                                                                                                   |
| ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `solvable_by_ai`          | `value` (true or false), `confidence` (0 to 1), `reason` (one sentence). R1.                                                                                              |
| `clarity`                 | `is_clear`, `missing_information` (a list, e.g. `["exact error message"]`), `suggested_rewrite` (required when `is_clear` is false). R2.                                  |
| `classification`          | `module`: one of `finance`, `inventory`, `sales`, `procurement`, `hr_payroll`, or `other` if none fits. R6.   |
| `requires_technical_team` | true if a developer is needed. R4.                                                                                                                                        |
| `visibility`              | `"manual"` = goes to a person (not handled by AI) · `"technical_restricted"` = developer fix, kept private · `"direct"` = can be shown to all                             |
| `solution`                | Text that is safe to show to the client and support staff: `summary`, `steps`, `audience`. **Never** put the developer fix here. Null only when visibility is `"manual"`. |
| `technical_solution`      | The developer fix: `root_cause_hypothesis`, `fix_steps`. Null when no developer is needed.                                                                                |
| `citations`               | The knowledge-base sources you used: past ticket IDs (`T-10001`) and/or module note IDs (`MOD-FINANCE`). R3.                                                              |
| `similar_ticket_ids`      | Past tickets that look like this one (may be empty).                                                                                                                      |
| `confidence`              | 0 to 1: how sure you are that the solution is right. R7.                                                                                                                  |
| `telemetry`               | `latency_ms`, `input_tokens`, `output_tokens`, `cost_usd`, `model` for this ticket. For a local model, `cost_usd` is 0. R8.                                               |

## 2. Extras: good to use

Using these techniques and architectures will help your submission rank higher.

| Extra                      | Idea                                                                                                                                         |
| -------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| MCP server                 | Expose knowledge-base search and/or your ticket assistant as MCP tools, so an AI client such as Claude Desktop or an IDE agent can call them |
| GraphRAG / knowledge graph | Link modules, error codes, settings, past tickets and module notes in a graph, and use it to find answers                                    |
| Smarter retrieval          | Hybrid keyword + vector search, re-ranking, query rewriting, multi-step or agent-style retrieval                                             |
| Safety                     | Defence against manipulative ticket text, hiding personal data, refusing when unsure                                                         |
| Cost / speed               | Caching, a small model for easy steps and a bigger model for hard ones.                                                                      |

For every extra you build, explain in your report **why it is better than the simpler option** and **show what it changed** (a number or a real example).

## 3. Commands your code must support

We will run your code ourselves, so these commands must work **exactly as written**, from the root of your repo, after the setup steps in your repo's README:

```bash
# 1. Build your search index (or do nothing if you don't need one)
python -m solution index --tickets data/tickets/past_tickets.json

# 2. Analyse tickets: reads a JSONL file (one ticket per line, in the format of ticket_input.schema.json), writes a JSONL of predictions (one line per ticket)
#    To try it, make a file from the `input` part of the tickets in practice_tickets.json.
python -m solution predict --input my_tickets.jsonl --output predictions.jsonl

# 3. Compute the 5 metrics on a file with correct answers, and write metrics.json
python -m solution evaluate --gold data/tickets/practice_tickets.json --out submission/metrics.json

# 4. Show one ticket as a given person would see it (prints JSON to the screen)
python -m solution view --predictions predictions.jsonl --ticket-id T-90001 --role client
python -m solution view --predictions predictions.jsonl --ticket-id T-90001 --role developer --user dev_17 --assigned-to dev_17
```

What each command must do:

| Command    | Rules                                                                                                                                                                                                                                                                                     |
| ---------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `index`    | Must be repeatable: running it twice gives the same result.                                                                                                                                                                                                                               |
| `predict`  | The input lines look like `data/schema/ticket_input.schema.json`. Write exactly one output line per input ticket, with the same `ticket_id`. **Skip none.** If a ticket fails, still write a line for it (for example with `visibility = "manual"`). Must work for any number of tickets. |
| `evaluate` | Reads a file in the same format as `practice_tickets.json` (a list of `{"input": ..., "gold": ...}` items). Runs your system on every `input`, compares with `gold`, and writes `metrics.json` (see `validation/VALIDATION.md`). **Ignore any extra fields** you don't recognise in `gold`.                      |
| `view`     | `--role` is one of `client`, `support`, `functional`, `developer`. `--user` and `--assigned-to` are given only for developers. Prints JSON containing **only** what that person may see (see the visibility rule in the main [README](../README.md)). The exact field names in the view are up to you.                                       |

## 4. Setup and tools

Use whatever tools you like. This is just what we expect to see.

- **Language:** we wrote the commands for Python (3.10 or newer). If you prefer another language, that's fine. Just make the same four commands work, even if it's through a small script, and say how in your README.
- **README:** write the steps to run your project from a fresh clone, so we can run it too.
- **Keys and settings:** keep your model name and API key in environment variables and list them in a `.env.example` file. Please don't commit real keys.
- **Model:** any provider or a local model is fine, for example OpenAI, Anthropic, Google, Groq or Ollama. We'll run your code with our own key for the same model, so mention which one you used.
- **No paid account?** A free tier or a local model is fine.
- **Database:** if you use one, it's easiest for us if it runs on your machine (Chroma, LanceDB, FAISS, Kùzu, SQLite, or `docker compose up`), so we don't need to sign up anywhere.
- **Frameworks:** LangChain, LlamaIndex, LangGraph or plain code, your choice. A Dockerfile is nice to have.
