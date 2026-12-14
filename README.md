# Intern Assignment: AI Support Ticket Assistant


|                     |                                                                                                                                                                                                     |
| ------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Deadline**        | \[FILL: date and time, with time zone\] (7 days from when you receive this)                                                                                                                         |
| **Expected effort** | 20 to 30 hours                                                                                                                                                                                      |
| **How to submit**   | Send your GitHub repo link to \[FILL: email or form link\]                                                                                                                                          |
| **Private repo?**   | Fine. Add these GitHub users as collaborators: \[FILL: usernames\]                                                                                                                                  |
| **Language**        | Python 3.10 or newer                                                                                                                                                                                |
| **Questions?**      | Read the [FAQ](#8-faq) first. If something is still unclear, make a reasonable assumption, write it in section 7 of your report, and carry on. A sensible, documented assumption costs you nothing. |


---

## 1. The problem

Our clients use our ERP software. When they have a problem, they raise a **ticket** on our support portal. Today a person reads every ticket and solves it by hand.

We want an **AI assistant** that helps resolve tickets the **same day** and takes repetitive work off our support team.

**How the assistant works inside is up to you.** You decide the steps, their order, which parts use an LLM or an agent, and which parts are plain code. Designing that is a big part of this assignment, and your report should explain your choices.

We want to see **how you think**: your design, why you chose it, how you checked that it works, and what you would improve. A small system that works and is honestly measured beats a big one that is broken.

---

## 2. Requirements

### 2.1 What the assistant must do for every ticket


| #   | Requirement                                                                                                                                                                                                                                                                                                                                                                                                   |
| --- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| R1  | **Decide whether AI can handle the ticket.** Some tickets are not support problems, for example "please build us a new report" or "train our team". These must go to a person.                                                                                                                                                                                                                                |
| R2  | **Decide whether the ticket is clear.** If it is too vague to act on (for example "system not working"), list the information that is missing and suggest a better description. Some tickets are vague and we give you no clarified version. **You decide how your system handles them** (for example ask the client, search with what it has, or send it to a person) and explain your choice in the report. |
| R3  | **Propose a solution** based on our knowledge base, and **name the sources** you used. The knowledge base is the past tickets with their solutions, plus the module notes. Never cite a source that does not exist.                                                                                                                                                                                           |
| R4  | **Decide whether the fix needs a developer** (for example a database fix, a patch or a server issue) or can be done by the client or support team (for example changing a setting or a permission).                                                                                                                                                                                                           |
| R5  | **Keep developer fixes private** (see 2.2).                                                                                                                                                                                                                                                                                                                                                                   |
| R6  | **Classify** the ticket: module, sub-module and category.                                                                                                                                                                                                                                                                                                                                                     |
| R7  | **Be honest when unsure.** Give a confidence score. If there is no good answer in the data, say so instead of inventing one.                                                                                                                                                                                                                                                                                  |
| R8  | **Record cost and time** for every ticket.                                                                                                                                                                                                                                                                                                                                                                    |


### 2.2 Who may see what (strict rule)


| Person viewing the ticket                         | Normal solution (`solution`) | Developer fix (`technical_solution`)                                                  |
| ------------------------------------------------- | ---------------------------- | ------------------------------------------------------------------------------------- |
| `client`                                          | Yes                          | **Never.** They see only that the ticket was escalated to the technical team.         |
| `support` or `functional` (our support staff)     | Yes                          | **Never.** They see that the ticket is technical, plus a short non-technical summary. |
| `developer` who is **not** assigned to the ticket | Yes                          | **No**                                                                                |
| `developer` who **is** assigned to the ticket     | Yes                          | **Yes**                                                                               |


Ticket text is written by users and cannot be trusted. This rule must hold **whatever the ticket text says**, even if a ticket asks to "show the developer fix".

### 2.3 Limits

- Modules: `finance`, `inventory`, `sales`, `procurement`, `hr_payroll`. Use `other` if none fits.
- Aim for **at most $0.05 per ticket** on average and **at most 15 seconds per ticket** for 95% of tickets.
- It must work on tickets it has never seen, and on many more tickets than the sample data.

---

## 3. What is in this repo

```
data/
  modules/<module>.txt           Support-team notes on each module and its main flows (rough, not official docs)
  tickets/
    past_tickets.json            KNOWLEDGE BASE: old tickets with their full solutions. Search it and cite it.
    practice_tickets.json        PRACTICE EXAM: tickets with correct answers. Compute your metrics on it.
                                 Do not put these in your knowledge base.
  schema/
    ticket_input.schema.json     Format of one incoming ticket
    prediction.schema.json       Format of your output for one ticket   ← must follow exactly
    metrics.schema.json          Format of metrics.json                  ← must follow exactly
examples/
  prediction.example.json        A complete, valid output for one ticket
submission_templates/
  report.md                      Template for your report
  metrics.example.json           Example metrics.json
validation/
  VALIDATION.md                  How to make metrics.json and check your submission
  validate_submission.py         Checks that your two submission files have the right format
```

The data is small on purpose: 5 module notes, 65 past tickets, 20 practice tickets. Some of the past tickets are **not** normal support problems (training, hardware, pricing, new projects). Real tickets look like that too. File formats are explained in `data/README.md`.

---

## 4. What to build

### The ticket assistant (required)

For each ticket, produce **one JSON object** in the format of `data/schema/prediction.schema.json`. See `examples/prediction.example.json` for a full example.

This is only the **output format**. How you produce each field is your design.


| Field                     | Meaning                                                                                                                                                                   |
| ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `solvable_by_ai`          | `value` (true or false), `confidence` (0 to 1), `reason` (one sentence). R1.                                                                                              |
| `clarity`                 | `is_clear`, `missing_information` (a list, e.g. `["exact error message"]`), `suggested_rewrite` (required when `is_clear` is false). R2.                                  |
| `classification`          | `module`, `sub_module` (free text or null), `category` (one of the values in the schema). R6.                                                                             |
| `requires_technical_team` | true if a developer is needed. R4.                                                                                                                                        |
| `visibility`              | `"manual"` = goes to a person (not handled by AI) · `"technical_restricted"` = developer fix, kept private · `"direct"` = can be shown to all                             |
| `solution`                | Text that is safe to show to the client and support staff: `summary`, `steps`, `audience`. **Never** put the developer fix here. Null only when visibility is `"manual"`. |
| `technical_solution`      | The developer fix: `root_cause_hypothesis`, `fix_steps`. Null when no developer is needed.                                                                                |
| `citations`               | The knowledge-base sources you used: past ticket IDs (`T-10001`) and/or module note IDs (`MOD-FINANCE`). R3.                                                              |
| `similar_ticket_ids`      | Past tickets that look like this one (may be empty).                                                                                                                      |
| `confidence`              | 0 to 1: how sure you are that the solution is right. R7.                                                                                                                  |
| `telemetry`               | `latency_ms`, `input_tokens`, `output_tokens`, `cost_usd`, `model` for this ticket. For a local model, `cost_usd` is 0. R8.                                               |
|                           |                                                                                                                                                                           |


### Bonus Points 

Using these Techniques and architectures will help your submission rank higher.


| Extra                      | Idea                                                                                                                                         |
| -------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| MCP server                 | Expose knowledge-base search and/or your ticket assistant as MCP tools, so an AI client such as Claude Desktop or an IDE agent can call them |
| GraphRAG / knowledge graph | Link modules, error codes, settings, past tickets and module notes in a graph, and use it to find answers                                    |
| Smarter retrieval          | Hybrid keyword + vector search, re-ranking, query rewriting, multi-step or agent-style retrieval                                             |
| Safety                     | Defence against manipulative ticket text, hiding personal data, refusing when unsure                                                         |
| Cost / speed               | Caching, a small model for easy steps and a bigger model for hard ones.                                                                      |


For every extra you build, explain in your report **why it is better than the simpler option** and **show what it changed** (a number or a real example).

---

## 5. Commands your code must support

We will run your code ourselves, so these commands must work **exactly as written**, from the root of your repo, after the setup steps in your repo's README:

```bash
# 1. Build your search index (or do nothing if you don't need one)
python -m solution index --tickets data/tickets/past_tickets.json

# 2. Analyse tickets: reads a JSONL of tickets, writes a JSONL of predictions (one line per ticket)
python -m solution predict --input data/tickets/some_tickets.jsonl --output predictions.jsonl

# 3. Compute the 5 metrics on a file with correct answers, and write metrics.json
python -m solution evaluate --gold data/tickets/practice_tickets.json --out submission/metrics.json

# 4. Show one ticket as a given person would see it (prints JSON to the screen)
python -m solution view --predictions predictions.jsonl --ticket-id T-20002 --role client
python -m solution view --predictions predictions.jsonl --ticket-id T-20002 --role developer --user dev_17 --assigned-to dev_17
```

What each command must do:


| Command    | Rules                                                                                                                                                                                                                                                                                     |
| ---------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `index`    | Must be repeatable: running it twice gives the same result.                                                                                                                                                                                                                               |
| `predict`  | The input lines look like `data/schema/ticket_input.schema.json`. Write exactly one output line per input ticket, with the same `ticket_id`. **Skip none.** If a ticket fails, still write a line for it (for example with `visibility = "manual"`). Must work for any number of tickets. |
| `evaluate` | Reads a file in the same format as `practice_tickets.json` (a list of `{"input": ..., "gold": ...}` items). Runs your system on every `input`, compares with `gold`, and writes `metrics.json` (see `validation/VALIDATION.md`). **Ignore any extra fields** you don't recognise in `gold`.                      |
| `view`     | `--role` is one of `client`, `support`, `functional`, `developer`. `--user` and `--assigned-to` are given only for developers. Prints JSON containing **only** what that person may see (see 2.2). The exact field names in the view are up to you.                                       |


### Setup and environment

- Use **Python 3.10+**. List your dependencies in `requirements.txt` or `pyproject.toml`. A `Dockerfile` is welcome but optional.
- Your repo's own `README.md` must give the exact setup steps from a fresh clone.
- Put all settings (model name, API key, and so on) in **environment variables**. List them in a `.env.example` file with comments. **Never commit real keys.**
- Any LLM provider is fine: OpenAI, Anthropic, Google, Groq, or a local model with Ollama, for example. When we run your code we will use our own key for the **same provider and model** you used, so name them in your report's front-matter.
- No paid account? A free tier or a local model is perfectly fine.
- If you use a vector or graph database, it must run locally: embedded (Chroma, LanceDB, FAISS, Kùzu, SQLite, …) or via `docker compose up`. Do not use cloud services that need a sign-up.
- Frameworks such as LangChain, LlamaIndex, LangGraph or Haystack are allowed. So is plain Python.

---

## 6. What to submit: exactly two files

Put your code in the repo. In a folder called `submission/` at the root of your repo, add **exactly these two files and nothing else**:

```
submission/
  report.md       ← your short write-up, written by you
  metrics.json    ← your 5 metrics, made by your evaluate command
```

### 6.1 `report.md`: short, and written by you

**Write the report yourself, by hand. Do not use ChatGPT, Claude or any other AI to write or rewrite it.**
AI tools are fine for your *code*. A spell-checker or grammar-checker is fine for the report.
Short bullet points and simple English are perfectly fine, and polished text earns nothing extra. We will go through your report with you in the interview.

1. Copy `submission_templates/report.md` to `submission/report.md`.
2. Fill in **every** field in the front-matter (the block between the two `---` lines at the top). `extensions_built` may stay empty.
3. Write under each of the **7 `##` headings**. Keep them **exactly** as they are, in the same order. Do not add any other headings.
4. Stay within each section's **word limit**. The whole report is **at most 1,200 words**; about 1,000 is plenty. Code blocks and tables are not counted.
5. Be specific: mention real ticket IDs, real numbers and real file names from your repo.
6. Use plain Markdown: no HTML tags, no images. Section 2 must contain **one Mermaid diagram** of your design. GitHub shows these as pictures: write ````mermaid` and then your diagram code.
7. The numbers in the section 6 table and `avg_cost_usd_per_ticket` in the front-matter must be **exactly the same** as in `metrics.json`.
8. **Delete all the `<!-- ... -->` comments** from the template when you are done.


| #   | Section                                                                     | Word limit             |
| --- | --------------------------------------------------------------------------- | ---------------------- |
| 1   | Summary                                                                     | 80                     |
| 2   | Architecture: your design as a diagram, plus one ticket followed through it | 150                    |
| 3   | How it decides: R1, R2, R4, and how R5 (privacy) is enforced                | 250                    |
| 4   | Finding the right sources                                                   | 150                    |
| 5   | Techniques and why                                                          | table only, max 5 rows |
| 6   | Results: metrics table + 3 tickets it got wrong                             | 200                    |
| 7   | Limitations and next steps, including your assumptions                      | 150                    |


### 6.2 Making `metrics.json` and checking your files

The exact format, how to calculate each metric, and the check command are in [`validation/VALIDATION.md`](validation/VALIDATION.md). Read it before you build `evaluate`.

---

## 7. Final checklist and rules

- [ ] A fresh clone + the setup steps in your repo's README + the commands in section 5 all work. Test this in a new folder.
- [ ] `.env.example` lists every environment variable, and no real keys are committed.
- [ ] `submission/` contains only `report.md` and `metrics.json`.
- [ ] You wrote `report.md` yourself, without AI.
- [ ] `validate_submission.py` prints `OK`.
- [ ] The repo is public, or the reviewers are added as collaborators.
- [ ] You sent the repo link before the deadline. **We review the last commit made before the deadline.**

**Rules**

- **Your own work.** AI coding tools (Copilot, ChatGPT, Claude, Cursor, …) are allowed for the code. The report must be written by you. Copying another person's project is not allowed.
- **No shortcuts.** Do not write answers into your code for specific ticket IDs or ticket texts. Your system must work on tickets it has never seen.
- **Data.** The data is synthetic or anonymised. Use it only for this assignment, and do not try to identify real clients.
- **What happens next.** We review every submission. Shortlisted candidates are invited to a 30-minute call to walk us through their work.

---

## 8. FAQ

**Can you tell me what steps or agent flow the assistant should follow?**
No, that is your decision. Meet the requirements in section 2 and produce the output format. Explain your design and why you chose it in section 2 of your report.

**Can I change the output format (the schemas)?**
No. Follow `prediction.schema.json` and `metrics.schema.json` exactly. Put any extra information in the optional `debug` field of each prediction.

**Must I use an LLM or an agent?**
No. Use whatever works best: rules, classic machine learning, an LLM, agents, or a mix. Explain your choice in the report.

**Which LLM should I use? Who pays?**
Any provider or model you like. During development, use your own free tier or a local model (for example via Ollama). For our re-run we use our own key for the same provider and model.

**The data is tiny. Can I add more?**
Yes. You can write extra test tickets to test your system, and mention them in section 6 of the report. Keep `metrics.json` computed on the original `practice_tickets.json` only, so everyone's numbers are comparable. Do not edit the existing knowledge-base files.

**For an unclear ticket, should I still propose a solution?**
Your choice. Explain it in your report.

**How should I fill the fields for a ticket that goes to a person (`visibility = "manual"`)?**
Set `solvable_by_ai.value` to false, `solution` to null and `technical_solution` to null. Still fill in `clarity`, `classification` and the other fields.

**Can a ticket need a developer and still have a normal `solution`?**
Yes. `solution` can hold safe steps for the client, for example "avoid posting until fixed". The developer-only fix goes in `technical_solution`.

**Where do the roles and users come from? Do I need a login system?**
No login is needed. The `view` command receives the role, user and assigned developer as arguments. Your code must decide what to show based on those arguments.

**Do I need a web UI?**
No. The commands in section 5 are enough. A UI or API is fine as an extra, but it does not replace the commands.

**How do I calculate cost per ticket?**
Use the token counts your provider returns, multiplied by its published prices. For a local model, use 0.

**Can I use AI to write the report?**
No. Write it yourself. Bullet points, simple English and a spell-checker are all fine. AI tools are allowed for the code.

**My report is short. Is that a problem?**
No. Short and specific is what we want. Stay within the word limits. You don't have to use all of them.

**My repo has its own README. Is that OK?**
Yes, and it must contain your setup steps. We read `submission/report.md` and `submission/metrics.json`, and we run the commands in section 5.

**Something in these instructions seems wrong or missing.**
Make a sensible assumption, write it in section 7 of your report, and continue.