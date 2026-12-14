# `report.md`: short, and written by you

**Write the report yourself, by hand. Do not use ChatGPT, Claude or any other AI to write or rewrite it.**
AI tools are fine for your *code*. A spell-checker is fine for the report. Anything that rewrites your sentences, including AI grammar tools, is not.
Short bullet points and simple English are perfectly fine, and polished text earns nothing extra. We will go through your report with you in the interview.

1. Copy `submission_templates/report.md` to `submission/report.md`.
2. Fill in **every** field in the front-matter (the block between the two `---` lines at the top). `extensions_built` may stay empty.
3. Write under each of the **7 `##` headings**. Keep them **exactly** as they are, in the same order. Do not add any other headings.
4. Stay within each section's **word limit**. The whole report is **at most 1,200 words**; about 1,000 is plenty. Code blocks and tables are not counted.
5. Be specific: mention real ticket IDs, real numbers and real file names from your repo.
6. Use plain Markdown: no HTML tags, no images. Section 2 must contain **one Mermaid diagram** of your design. GitHub shows these as pictures: start the block with three backticks and the word `mermaid`, put your diagram code inside, and close it with three backticks. `submission_templates/report.md` shows how.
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
