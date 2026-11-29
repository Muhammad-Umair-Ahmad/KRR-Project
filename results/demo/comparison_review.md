# Review of the saved ten-CQ comparison

Assistant-assisted review on 29 November 2026 of the full answers in
`results/eval/ollama_qwen2.5-coder_3b/questions/comparison.csv`, not just the shortened display table.
These are proposed qualitative assessments for the team to verify, not fabricated human verdicts.
Original raw answers, automatic scores and blank final-review columns remain unchanged.
The selected set contains ten original questions: CQ01–CQ08, CQ11 and CQ12; their original IDs are preserved.

Both conditions used `ollama:qwen2.5-coder:3b`, temperature 0, seed 42 and max_tokens 600 according
to the saved summary. This historical run has no recorded code/graph fingerprints, so it cannot be
claimed to be a fresh comparison of today's revision. To rerun after final changes, start Ollama and
use `python -m kisan eval`; preserve any run you intend to cite before regenerating its files.
The automated first-pass result was A 0/10, B 3/10. It is a key-item matcher, not semantic accuracy.

| CQ | LLM-only A | Grounded B | Error/limitation to explain |
|---|---|---|---|
| CQ01 | Incorrect: invents a broad crop list and generic zones. | Partial: source-backed Cotton/Guar windows, but omits Rice. | Retrieval evidence can be available while the model drops required facts. Check query 01. |
| CQ02 | Does not answer the dataset join; admits no access. | Incorrect: assigns the same breeder to all joined varieties. | Valid citations do not support the universal breeder claim. Query 02 has multiple breeders. |
| CQ03 | Does not provide the requested workbook entries. | Useful bounded answer: 196 distinct Wheat varieties and seven named status/year examples. | A displayed excerpt is not the full list. Preserve the source's year/status interpretation; workbook edition is unverified. |
| CQ04 | Does not provide counts. | Incorrect: mistakes 40 displayed evidence items for the number of varieties per crop. | Query 04 groups by crop/status (105 groups); Wheat rec=174, disc=22. Evidence truncation is not an aggregation. |
| CQ05 | Incorrect inverse name “wheatOf”. | Incomplete: points at citation IDs without stating concrete hasVariety links. | Query 05 supplies actual pairs; a citation list alone does not answer the question. |
| CQ06 | Partial: four of eight cereals. | Lists all eight cereals; omits an explicit explanation of the resulting Crop types. | Automatic pass is reasonable for entity coverage; show the subclass axiom and inferred rdf:type Crop in viva. |
| CQ07 | Gives unsupported disease terms for the specified archive. | Returns the matching rust/leaf-spot terms. | Do not turn unvalidated Q&A co-mentions into diagnosis or confirmed crop-pathogen facts. Counts are available in query 07. |
| CQ08 | Vague mention statement without schema path or record examples. | Vague, citation-heavy statement; does not explain mentionsCrop subPropertyOf mentionsEntity. | Show the actual inferred record→mentionsEntity→Wheat triples and subproperty axiom, query 08. |
| CQ11 | Admits it cannot identify the requested PDF passages. | Incomplete: describes ministry activities with citations, omits the requested physical page numbers. | Source metadata exists in evidence but must be surfaced in the answer or expanded source panel. Query 11 provides it. |
| CQ12 | Does not provide the historical indicators. | Correctly reports 6.25%, 24% and 37.4%, with evidence IDs. | These are historical reported figures, not current live indicators. Query 12 supplies provenance. |

For a final comparison, each team member should inspect the underlying evidence and fill the
`final_correct_A`, `final_correct_B`, unsupported-claim and notes columns of `manual_review.csv` using
an agreed rubric (complete, partial, incorrect, justified abstention). Document the rubric and any
mapping to binary scores. Honest abstention is preferable to invention, but it does not count as a
complete answer to a supported CQ. Do not silently replace the saved errors with current answers.

A useful limitation statement for the viva: the graph improves evidence access and supports exact
SPARQL answers, but the small language model can still omit Rice, collapse distinct breeders, or
confuse retrieved-row limits with counts. The structured evidence, scope flags and deterministic
refusals help expose these failures; citation validity alone does not eliminate hallucination.
