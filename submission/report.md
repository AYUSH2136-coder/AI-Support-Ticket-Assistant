---
candidate_name: "Ayush Pradhan"
github_repo: "https://github.com/AYUSH2136-coder/AI-Support-Ticket-Assistant.git"
llm_models: [none]                # provider, model and purpose, e.g. ["OpenAI gpt-x (solutions)"]. Use ["none"] if no LLM is used.
embedding_model: "TF-IDF"           # e.g. "bge-small-en". Use "none" if none is used.
retrieval: "Hybrid: exact_code_matching + TF-IDF + BM25"                 # one line, e.g. "BM25 + vector search, top 5"
storage: [Local JSON and Pickle files]                   # e.g. ["LanceDB"] or ["JSON files"]
extensions_built: [smarter_retrieval, safety]          # optional extras built, from: mcp, graphrag, smarter_retrieval, better_testing, safety, cost_speed
avg_cost_usd_per_ticket: 0.0  # must equal the value in metrics.json
p95_latency_seconds: 0.0028      # 95% of tickets complete within this many seconds
---

# Report

## 1. Summary
AI Support Ticket Assistant is tool that helps support engineers to resolve tickets more efficiently. It uses a hybrid approach to find the most relevant information for a ticket and provides a solution based on that information. It also has a safety feature that prevents the assistant from providing any information that could be harmful to the user. This assistant has a modular architecture which allows it to be easily extended with new features such as MCP, LLMs, GraphRAGs, etc.


## 2. Architecture

```mermaid

flowchart TD
    A["ERP Support Ticket<br/>JSONL Input"] --> B["CLI & Pydantic<br/>Schema Validation"]

    B --> C["Hybrid Retrieval Engine"]
    C --> D["Decision Engine"]

    subgraph KB["Knowledge Base"]
        E["60 Historical Tickets"]
        F["5 ERP Module Notes"]
        G["Technical Records<br/>Restricted"]
    end

    E --> C
    F --> C
    G --> C

    D --> H["Solvability Assessment"]
    D --> I["Clarity Detection"]
    D --> J["Module Classification"]
    D --> K["Technical Routing"]

    H --> L["Solution Synthesizer"]
    I --> L
    J --> L
    K --> L
    C --> L

    L --> M["Evidence & Citation Selection"]
    M --> N["Confidence Scoring"]
    N --> O["Prediction JSONL Output"]

    O --> P["RBAC & Secure Viewer"]
    P --> Q["Client / Support / Functional"]
    P --> R["Assigned Developer"]

    N --> S["Telemetry"]
    S --> T["Cost & Latency Metrics"]
```
First, it validate the JSON schema of the input ticket using Pydantic for the data integrity After it passes the validation it uses hybrid retrieval system to find the most relevant information for the ticket from the knowledge base containing 60 historical ticket solutions, Restricted Technical records and 5 ERP modules. It then uses a decision engine to decide whether the ticket can be handled by the AI or it needs developer support. After this, both Hybrid and Decision Engine passes the information to the Solution Synthesizer.

Solution Synthesizer generates two solutions: One detailed solution which restricted to dev only and other safe-solution with normal explanition for client (Developer has access to both solutions). Then it verify the citation and evidences and calculate cofidence score and Telementry cost & latency and at last it generates the prediction JSONL output.

## 3. How it decides

Decision Engine is one of the main component of the system which is used for evalutating the ticket characteristics and making the routing decisions.

R1: can AI handle the ticket?
The system decides whether the AI can handle the ticket by using predefined patterns and signals from historical technical records to identify requests that fall outside the assistant's scope.

- R2: is the ticket clear?
The system check for the missing contexts and vague descriptions. If the information is insufficient then it make list of missing descriptions amd suggests ticket improvement to the client.

- R4: does it need a developer?
The system uses the technical indicators like Database error, Deadlocks, Backend Failure, Technical Error, etc and historical evidence to decide whether the ticket needs a developer or not

- R5: who sees what? How does your CODE prevent anyone except the assigned developer from seeing the fix, even if the ticket text asks for it? -->
The system uses these three checks: Role, User Identity and Assisgnment. It handles four types of roles client, support, fuctional, unssigned/assigned developer. Client only gets safe solution with notice, support, fuctional and unassigned developer gets safe and non-technical solution and assigned developer gets safe solution and restricted technical solutions. The claims in the ticket is never trusted because RBAC ignored the descriptions of the ticket and reads only CLI arguments for user assignment


## 4. Finding the right sources

The system uses Hybrid Retrieval Architecture for finding the right information for a ticket. It has three main techniques: Exact matching, TF-IDF and BM25. Exact matching finds the exact ticket or module note that matches the ticket. TF-IDF finds the ticket or module note that has the most similar words to the ticket. BM25 finds the ticket or module note that has the most similar words to the ticket and also considers the frequency of the words. This approach is chosen over a simple approach because of these limitations: 

Exact matching: Misses tickets that describe the same issue using different words.
TF-ID:May not recognize the importance of exact ERP error codes sufficiently.
BM25: Ranks term relevance but does not independently understand semantic meaning.


Combiend Technique: S=0.50C + 0.30T + 0.20B where C = exact matching score, T=TF-IDF score and B = BM25 score
## 5. Techniques and why

| Technique | Simpler option | Why I chose it | Evidence |
|---|---|---|---|
|Hybrid Retrieval|Keyword only retrieval|Combining Exact-matching, TF-IDF and BM25 improves the retrieval performance|*solution/retrieval/retriever.py*; *tests/test_retrieval.py* -> citation_hit_rate = 0.9333 (14/15 eligible practice tickets)|
|Deterministic Decision Engine|Use only LLM-based decision making|Repeatable and predictable decision for same input with no prompt-injection drift, easy to debug and testing|*solution/pipeline/decisions.py*; tests/test_pipeline.py* -> solvability_accuracy = 0.95 (19/20), clarity_f1 = 1.0, technical_routing_f1 = 0.8571, avg_cost_usd_per_ticket = 0.0|
|Evidence-Based Synthesis |Generate answer without any evidence retrieval|Reduces unsupported solutions and provides traceable citations from historical records|*solution/pipeline/synthesizer.py*; *tests/test_retrieval.py* -> 0 fabricated citations across all 20 practice predictions (all verified against index/manifest.json)|
|RBAC & Isolation |Store all records together and hide details using prompts|Prevents unaurthorized access of developer-only information through application-level authorization|*solution/retrieval/isolation.py*, *solution/security/rbac.py*; *tests/test_rbac.py* -> 10/10 developer-resolved past tickets isolated in index/technical_records.json with 0 leaked technical tokens in index/kb_records.json|
|Confidence Scoring & Telemetry|Return output without any confidence or generation cost|Provides the strength of the provided solution and tracks the operational cost and performance|*solution/pipeline/confidence.py*, *solution/pipeline/telemetry.py*; *tests/test_evaluation.py* -> 20/20 tickets (100%) under 15s: avg = 1.87 ms, p95 = 2.80 ms (0.0028 s), max = 4.22 ms, cost_usd = 0.0|

## 6. Results

| Metric | Value on practice_tickets |
|---|---|
| solvability_accuracy |0.95|
| clarity_f1 |1.0|
| technical_routing_f1 |0.8571|
| citation_hit_rate |0.9333|
| avg_cost_usd_per_ticket |0.0|

This this the actual metrics value of the system based on 5 evaluation metrics perfromed on 20 practice tickets. 

*NOTE: avg_cost_usd_per_ticket is 0.0 because system didn't use any LLM models for evaluation and solution generation.*

|Ticket |Metric |Expected |Predicted |
|---|---|---|---|
|T-20003 |Technical routing |Developer required |No developer required |
|T-20005 |Citation |T-10047 |MOD-PROCURMENT, T-100027, MOD-FINANCE |
|T-20017 |Solvability |Not AI-solvable |AI-solvable |

Reasons of  Error: 
-In ticket T-20003 cause is paraphrased issue lacked the exact error code, resulting in weak lexical retrieval.

-In ticket T-20005 retrieved sources were valid but did not match the expected evidence.

-In ticket T-20017, the cause is it requested to add new feature or customization which is required developer intervention but it classified it into AI-solvable

## 7. Limitations and next steps

The system evaluation revealed 3 main limitation: lexical retrieval struggled with paraphrased issue in T-20003, citation validation ensured source IDs were vald but not necessarily relevent, and incomplete rule patterns failed to identify a new-feature request as out of scope in T-20017

Next-Step of future improvements:

-LLM integration: Experiment current system with an LLM for solution generation.
-Semantic retrieval: Introduce a proper embedding model and vector search model to recognize paraphrase issue.
-Improved decision rules: Expand out of scope detection and test it against more varied features/customization request.
-Confidence calibration: Evaluate the confidence scores against actual correctness rather than treating heuristic scores as probabilities.