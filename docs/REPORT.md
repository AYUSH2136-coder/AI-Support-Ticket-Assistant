# `report.md`: short and written by the candidate

**The report must be written by the candidate, by hand. The use of ChatGPT, Claude or any other AI tool to write or rewrite it is not permitted.**

AI tools may be used for the code. A spell-checker may be used for the report. Any tool that rewrites sentences, including AI grammar tools, may not. Short bullet points and plain English are acceptable, and polished text earns no extra credit. The report will be discussed with the candidate in the interview.

## Instructions

1. Copy `submission_templates/report.md` to `submission/report.md`.
2. Complete **every** field in the front-matter (the block between the two `---` lines at the top). `extensions_built` may be left empty.
3. Write under each of the **7 `##` headings**. The headings must be kept **exactly** as they are, in the same order. No other headings may be added.
4. Stay within each section's **word limit**. The whole report must be **at most 1,200 words**; about 1,000 is sufficient. Code blocks and tables are not counted.
5. Be specific: refer to real ticket IDs, real numbers and real file names from the repository.
6. Use plain Markdown: no HTML tags and no images. Section 2 must contain **one Mermaid diagram** of the design. GitHub renders these as pictures. Start the block with three backticks and the word `mermaid`, place the diagram code inside, and close it with three backticks. `submission_templates/report.md` shows the format.
7. The numbers in the section 6 table and `avg_cost_usd_per_ticket` in the front-matter must be **identical** to those in `metrics.json`.
8. **Delete all `<!-- ... -->` comments** from the template before submitting.

## Sections and word limits

| #   | Section                                                                      | Word limit             |
| --- | ---------------------------------------------------------------------------- | ---------------------- |
| 1   | Summary                                                                      | 80                     |
| 2   | Architecture: the design as a diagram, plus one ticket followed through it   | 150                    |
| 3   | How it decides: R1, R2, R4, and how R5 (privacy) is enforced                 | 250                    |
| 4   | Finding the right sources                                                    | 150                    |
| 5   | Techniques and rationale                                                     | table only, max 5 rows |
| 6   | Results: metrics table and 3 tickets the system got wrong                    | 200                    |
| 7   | Limitations and next steps, including assumptions                            | 150                    |
