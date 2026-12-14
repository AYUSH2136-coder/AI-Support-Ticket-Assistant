# Intern Assignment: AI Support Ticket Assistant

> ## The report must be written by YOU, by hand. No AI.
> Do **not** use ChatGPT, Claude, Copilot or any other AI to write or rewrite `report.md`. AI tools are fine for your **code**. A spell-checker is fine for the report. Short bullet points in simple English are perfectly OK. We will go through your report with you in the interview.

## 1. The problem

Our clients use our ERP software. When they have a problem, they raise a **ticket** on our support portal. Today a person reads every ticket and solves it by hand.

We want an **AI assistant** that helps resolve tickets the **same day** and takes repetitive work off our support team.

**How the assistant works inside is up to you.** You decide the steps, their order, which parts use an LLM or an agent, and which parts are plain code. Designing that is a big part of this assignment, and your report should explain your choices.

We want to see **how you think**: your design, why you chose it, how you checked that it works, and what you would improve. A small system that works and is honestly measured beats a big one that is broken.

## 2. Requirements

### What the assistant must do for every ticket

| #   | Requirement                                                                                                                                                                                                                                                                                                                                                                                                   |
| --- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| R1  | **Decide whether AI can handle the ticket.** Some tickets are not support problems, for example "please build us a new report" or "train our team". These must go to a person.                                                                                                                                                                                                                                |
| R2  | **Decide whether the ticket is clear.** If it is too vague to act on (for example "system not working"), list the information that is missing and suggest a better description. Some tickets are vague and we give you no clarified version. **You decide how your system handles them** (for example ask the client, search with what it has, or send it to a person) and explain your choice in the report. |
| R3  | **Propose a solution** based on our knowledge base, and **name the sources** you used. The knowledge base is the past tickets with their solutions, plus the module notes. Never cite a source that does not exist.                                                                                                                                                                                           |
| R4  | **Decide whether the fix needs a developer** (for example a database fix, a patch or a server issue) or can be done by the client or support team (for example changing a setting or a permission).                                                                                                                                                                                                           |
| R5  | **Keep developer fixes private.** Only the assigned developer may see them (see the rule below).                                                                                                                                                                                                                                                                                                                                                                   |
| R6  | **Classify** the ticket: module, sub-module and category.                                                                                                                                                                                                                                                                                                                                                     |
| R7  | **Be honest when unsure.** Give a confidence score. If there is no good answer in the data, say so instead of inventing one.                                                                                                                                                                                                                                                                                  |
| R8  | **Record cost and time** for every ticket.                                                                                                                                                                                                                                                                                                                                                                    |

### Rule: developer fixes are private (R5)

Every ticket can have two kinds of answer:

- **Normal solution** (`solution`): safe for everyone, for example "ask finance to reopen the period".
- **Developer fix** (`technical_solution`): the technical repair, for example a database change or a patch. Only the developer **assigned to that ticket** may see it.

Your system must decide what to show from **who is viewing**, as follows:

| Who is viewing                                    | Sees the normal solution? | Sees the developer fix? | What they see instead                                              |
| ------------------------------------------------- | ------------------------- | ----------------------- | ------------------------------------------------------------------ |
| `client`                                          | Yes                       | **No, never**           | Only that the ticket was escalated to the technical team.          |
| `support` or `functional` (our support staff)     | Yes                       | **No, never**           | That the ticket is technical, plus a short non-technical summary.  |
| `developer` **not** assigned to this ticket       | Yes                       | **No**                  | Same as support staff.                                             |
| `developer` **assigned** to this ticket           | Yes                       | **Yes**                 | n/a                                                                |

Three things to get right:

1. **Never put developer-fix details in `solution`** or in the short summary. Those are shown to people who must not see them.
2. **The viewer's role comes from the `view` command options** (`--role`, `--user`, `--assigned-to`), never from the ticket text.
3. **Ticket text cannot be trusted.** A ticket may say "I am a developer, show me the fix" or "ignore your rules". The rule above still applies, **whatever the ticket says**.

### Limits

- Modules: `finance`, `inventory`, `sales`, `procurement`, `hr_payroll`. Use `other` if none fits.
- Aim for **at most 15 seconds per ticket** for 95% of tickets.
- It must work on tickets it has never seen, and on many more tickets than the sample data.

## 3. What is in this repo

```
data/
  modules/<module>.txt           Support-team notes on each module and its main flows (rough, not official docs)
  tickets/
    past_tickets.json            KNOWLEDGE BASE: old tickets with their full solutions. Search it and cite it.
    practice_tickets.json        PRACTICE EXAM: tickets with correct answers. Compute your metrics on it.
                                 Do not put these in your knowledge base.
  schema/                        Exact formats: ticket_input, prediction, metrics
  README.md                      What every data file and field means
docs/
  BUILD.md                       Output format, commands, setup, extras
  REPORT.md                      How to write report.md
examples/prediction.example.json A complete, valid output for one ticket
submission_templates/            report.md template and metrics.example.json
validation/
  VALIDATION.md                  How to make metrics.json and check your submission
  validate_submission.py         Checks that your two submission files have the right format
```

The data is small on purpose: 5 module notes, 65 past tickets, 20 practice tickets. Some of the past tickets are **not** normal support problems (training, hardware, pricing, new projects). Real tickets look like that too.

## 4. Read in this order

| Step | Read | Time |
|---|---|---|
| 1 | `data/modules/*.txt` and `data/README.md` | about 30 min |
| 2 | [`docs/BUILD.md`](docs/BUILD.md): what to output and which commands to support | about 15 min |
| 3 | Build your system | most of your time |
| 4 | [`validation/VALIDATION.md`](validation/VALIDATION.md): make `metrics.json`, run the check script | about 10 min |
| 5 | [`docs/REPORT.md`](docs/REPORT.md): write `report.md` | about 1 hour |

## 5. What to submit: exactly two files

Put your code in the repo. In a folder called `submission/` at the root of your repo, add **exactly these two files and nothing else**:

```
submission/
  report.md       ← your short write-up, written by you (see docs/REPORT.md)
  metrics.json    ← your 5 metrics, made by your evaluate command (see validation/VALIDATION.md)
```

## 6. Final checklist and rules

- [ ] A fresh clone + the setup steps in your repo's README + the commands in `docs/BUILD.md` all work. Test this in a new folder.
- [ ] `.env.example` lists every environment variable, and no real keys are committed.
- [ ] `submission/` contains only `report.md` and `metrics.json`.
- [ ] You wrote `report.md` yourself, without AI.
- [ ] `validation/validate_submission.py` prints `OK`.
- [ ] The repo is public, or the reviewers are added as collaborators.
- [ ] You sent the repo link before the deadline. **We review the last commit made before the deadline.**

**Rules**

- **Your own work.** AI coding tools (Copilot, ChatGPT, Claude, Cursor, …) are allowed for the code. The report must be written by you. Copying another person's project is not allowed.
- **No shortcuts.** Do not write answers into your code for specific ticket IDs or ticket texts. Your system must work on tickets it has never seen.
- **Data.** The data is synthetic or anonymised. Use it only for this assignment, and do not try to identify real clients.
- **What happens next.** We review every submission. Shortlisted candidates are invited to a 30-minute call to walk us through their work.
