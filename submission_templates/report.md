---
candidate_name: ""
github_repo: ""
llm_models: []                # provider, model and purpose, e.g. ["OpenAI gpt-x (solutions)"]. Use ["none"] if no LLM is used.
embedding_model: ""           # e.g. "bge-small-en". Use "none" if none is used.
retrieval: ""                 # one line, e.g. "BM25 + vector search, top 5"
storage: []                   # e.g. ["LanceDB"] or ["JSON files"]
extensions_built: []          # optional extras built, from: mcp, graphrag, smarter_retrieval, better_testing, safety, cost_speed, phase2
avg_cost_usd_per_ticket: 0.0  # must equal the value in metrics.json
p95_latency_seconds: 0.0      # 95% of tickets complete within this many seconds
---

<!-- THIS REPORT MUST BE WRITTEN BY THE CANDIDATE. The use of ChatGPT, Claude or any other AI to write or rewrite it is not permitted.
     A spell-checker is acceptable. Short bullet points and plain English are acceptable.
     The assessment concerns the candidate's own reasoning, not polished text. The report will be discussed in the interview.

     Rules:
     - Keep the 7 "## N." headings exactly as written, in this order. Do not add ### headings.
     - Stay within each section's word limit (shown in brackets). Code blocks and tables are not counted.
     - About 1,000 words in total is sufficient.
     - Be specific: name real ticket IDs, real numbers and real files from the repository.
     - Delete all comments such as this one before submitting. -->

# Report

## 1. Summary
<!-- [max 80 words] What was built, and what is the strongest aspect of the solution? -->

## 2. Architecture
<!-- [max 150 words + one diagram]
     The steps and flow of the assistant are the candidate's own design. Show them in ONE Mermaid diagram.
     Then, in numbered steps, follow ONE ticket from practice_tickets.json (name its ID) through the system.
     State in one line why this flow was chosen over a simpler one. -->
```mermaid
flowchart LR
  A[New ticket] --> B[...]
```

## 3. How it decides
<!-- [max 250 words] Bullet points are acceptable. In a few lines each:
     - R1: can AI handle the ticket? How does the system decide?
     - R2: is the ticket clear? How does the system decide?
     - R4: does it need a developer? How does the system decide?
     - R5: who sees what? How does the CODE prevent anyone except the assigned developer from seeing the fix,
       even if the ticket text asks for it? -->

## 4. Finding the right sources
<!-- [max 150 words] How are the right past tickets and module notes found for a new ticket?
     Why this approach and not a simpler one? -->

## 5. Techniques and why
<!-- At most 5 rows. One row per important technique or optional extra. Short phrases are acceptable.
     "Evidence" = a number from testing, or a real ticket ID where the technique made a difference. -->
| Technique | Simpler option | Why it was chosen | Evidence |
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

<!-- Then: 3 tickets the system got wrong (or nearly wrong). For each one: ticket ID, what happened,
     why, and how it would be fixed. If extra tickets were written for testing, mention this in one line. -->

## 7. Limitations and next steps
<!-- [max 150 words] Where does the system fail? What would be done with one more week?
     List any assumptions made where the instructions were unclear. -->
