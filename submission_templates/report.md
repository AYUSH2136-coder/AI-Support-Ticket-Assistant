---
candidate_name: ""
github_repo: ""
llm_models: []                # provider + model + what it is used for, e.g. ["OpenAI gpt-x (solutions)"]. Write ["none"] if you use no LLM.
embedding_model: ""           # e.g. "bge-small-en". Write "none" if you use none.
retrieval: ""                 # one line, e.g. "BM25 + vector search, top 5"
storage: []                   # e.g. ["LanceDB"] or ["JSON files"]
extensions_built: []          # optional extras you built, from: mcp, graphrag, smarter_retrieval, better_testing, safety, cost_speed, phase2
avg_cost_usd_per_ticket: 0.0  # must be the same number as in metrics.json
p95_latency_seconds: 0.0      # 95% of tickets finish within this many seconds
---

<!-- WRITE THIS REPORT YOURSELF. Do not use ChatGPT, Claude or any other AI to write or rewrite it.
     A spell-checker or grammar-checker is fine. Short bullet points are fine. Simple English is fine.
     We care about YOUR thinking, not polished text. We will discuss this report with you in the interview.

     Rules:
     - Keep the 7 "## N." headings exactly as written, in this order. Do not add ### headings.
     - Stay within each section's word limit (shown in brackets). Code blocks and tables are not counted.
     - About 1,000 words in total is plenty.
     - Be specific: name real ticket IDs, real numbers and real files from your repo.
     - Delete all comments like this one before you submit. -->

# Report

## 1. Summary
<!-- [max 80 words] What did you build, and what is the one thing you are most proud of? -->

## 2. Architecture
<!-- [max 150 words + one diagram]
     The steps and flow of your assistant are your own design. Show them in ONE Mermaid diagram.
     Then, in numbered steps, follow ONE ticket from practice_tickets.json (name its ID) through your system.
     Say in one line why you chose this flow over a simpler one. -->
```mermaid
flowchart LR
  A[New ticket] --> B[...]
```

## 3. How it decides
<!-- [max 250 words] Bullet points are fine. In a few lines each:
     - R1, can AI handle it? How does your system decide?
     - R2, is it clear? How does your system decide?
     - R4, does it need a developer? How does your system decide?
     - R5, who sees what: how does your CODE stop anyone except the assigned developer from seeing the fix,
       even if the ticket text asks for it? -->

## 4. Finding the right sources
<!-- [max 150 words] How do you find the right past tickets and module notes for a new ticket?
     Why this way and not a simpler way? -->

## 5. Techniques and why
<!-- At most 5 rows. One row per important technique or optional extra. Short phrases are fine.
     "Evidence" = a number from your testing or a real ticket ID where it made a difference. -->
| Technique | Simpler option | Why I chose it | Evidence |
|---|---|---|---|
| | | | |

## 6. Results
<!-- [max 200 words, not counting the table]
     First, the table. The numbers must be EXACTLY the same as in metrics.json. -->
| Metric | Value on practice_tickets |
|---|---|
| solvability_accuracy | |
| clarity_f1 | |
| technical_routing_f1 | |
| citation_hit_rate | |
| avg_cost_usd_per_ticket | |

<!-- Then: 3 tickets your system got wrong (or nearly wrong). For each one: ticket ID, what happened,
     why, and how you would fix it. If you tested with your own extra tickets, mention it in one line. -->

## 7. Limitations and next steps
<!-- [max 150 words] Where does it fail? What would you do with one more week?
     List any assumptions you made where the instructions were unclear. -->
