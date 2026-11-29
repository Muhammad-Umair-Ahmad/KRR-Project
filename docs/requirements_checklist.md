# Project requirement evidence and remaining work

Source requirements: `docs/briefs/project_brief.docx` and `docs/briefs/iteration2_brief.docx`.
The instructor’s 29 November 2026 Classroom demo announcement supersedes the earlier recording requirement: video is optional and cannot replace the live configured-laptop demo. Keep all eight or more SPARQL queries available, show three inferred facts, answer an unseen question with evidence, and have each member explain their contribution.

This checklist describes verifiable repository evidence; it is not a claim of final submission.

| Requirement | Repository evidence | State |
|---|---|---|
| Problem and original 12-15 CQs, CQ-to-KG mapping | `iteration1/competency_questions.md`, `.json`; `project_status.md` | Present, original 15 preserved |
| Raw source material and cleaning/URI design | `data/raw`, source manifest; `iteration1/ontology_model.md`; recovered ingestion | Present; raw rebuild verified |
| RDF/RDFS/OWL, meaningful schema and >500 triples | `ontology/`; `rdf/instances.ttl`; build reports | Present; 312,852 explicit instance triples |
| Visualization | `iteration1/graph_explorer.html`, `knowledge_graph.pdf`, `visualization/` | Present; historical source-backed views |
| 8+ SPARQL queries and outputs | `sparql/queries`, `results/sparql` | 29 query files freshly executed (runtime trace query targets a separate graph) |
| 3+ explicit/schema/inferred examples | `results/iteration1/Inference`, symbolic reasoner; current explainability outputs | Three fresh recursively checked proofs in results/demo; four LLM explainability examples retained |
| Modern KG reasoning and evaluation | `src/kisan/reasoning/linkpred.py`, `results/linkpred` | TransE, 3 seeds, held-out ranks and baselines reproduced |
| Working natural-language KG/LLM application | `web/`, `app/`, `src/kisan/qa`; tests and audit outputs | API and Streamlit checked; generated claims still require review |
| Insufficient evidence handling | deterministic gaps/refusals and scope flags; regression tests | Present; missing treatment sources explicitly reported |
| Ten original CQs, same model/settings A/B | `eval/questions.yaml`; `results/eval/<model>/questions` | Actual execution recorded; final human verdicts pending |
| Additional pitch-facing experiment | `eval/extended_questions.yaml` | Separate from original CQ experiment; historical runs labelled |
| At least 3 current explainability examples | `python -m kisan explain`; outputs contain facts, rules and model text | Four current examples generated with actual rule premises; team review pending |
| Protégé/HermiT consistency | `ontology/kisan_zindabad_with_data.owl`, current validation summary | Full OWL2-DL profile + HermiT pass; initial native Protégé classification verified; rerun current file after reload |
| GraphDB independent execution | `scripts/graphdb.py`, `exports/graphdb/load-status.json`, `results/graphdb/summary.json` | Full 313,691-triple import and 29 queries passed; rename to final repository ID remains blocked by disk space |
| Consolidated final PDF with captioned actual screenshots | Historical Iteration 1 reports retained | Final two-iteration report and screenshots still to prepare |
| GitHub access, member usernames and representative commits | Origin URL found; historical team split retained | Member verification and instructor access pending; no fabricated history |
| Final submitted commit hash in report | Must identify the actual committed submission | Use the final pushed hash once all report work is complete |
| Live configured-laptop demo; optional backup recording | Later instructor announcement, 29 November 2026 | Video is optional; live demo remains required |
| Individual understanding and contribution statement | Historical user-supplied split in `iteration1/team.json` | Team must review/confirm current work and defend it in viva |

The existing ten extended questions were not ten verbatim originals. They are now retained separately;
the default comparison uses ten verbatim questions from the recovered original mapping. Automatic
scores are substring heuristics. Neither successful retrieval nor syntactically valid citations establish
semantic correctness. Preserve errors and limitations in the final discussion.

Before final submission, finish the deferred items above, run the documented commands from a clean
checkout, commit reviewed changes from the actual contributors' own accounts, and use that real commit
hash in the consolidated PDF. Do not backdate or manufacture development/contribution history.


The v1.2 connected workflow additionally supplies persistent farm context, explicit decision rules,
why-not explanations, scoped symptom/management/resistance/maturity claims, and SHACL-checked RDF
traces. `eval/farmer_journeys.yaml` has 30 authored cases with separate retrieval, citation, completeness
and refusal metrics. Original CQs remain unchanged. This does not complete the deferred report,
live viva, independent agronomic review, GraphDB execution or contributor verification.
