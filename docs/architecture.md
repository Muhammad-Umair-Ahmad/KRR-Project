# Architecture

```
 data/raw (6 files) ──Iteration 1 pipeline──► rdf/iteration1/instances_v1_0.ttl.gz
                                                     │
 data/curated/*.csv ──────────── kisan.build.upgrade_kg ──► rdf/instances.ttl (explicit, GraphDB)
                                                     │          rdf/structured.nt, rdf/text_index.jsonl
 ontology/archive v1.0 + additions_v1_1.ttl + advisory_v1_2.ttl ─ kisan.build.ontology ─► ontology/kisan_zindabad.ttl/.owl
                                                     │
                              kisan.reasoning.symbolic (7 OWL 2 RL/RDFS rules, rule provenance)
                                                     ▼
                                    rdf/inferred.nq  (named graph = rule)
                                                     │
            kisan.reasoning.linkpred (TransE) ──► results/linkpred/*.csv  (PREDICTED, never merged)
                                                     │
 question ─► qa.linker (labels/altLabels, dates) ─► qa.retriever (intent → SPARQL templates, BM25 fallback)
                                                     │  Evidence[E1..En]: statement, kind, triples, rule, source, locator
                                                     ▼
                         sufficient?  no ──► fixed "insufficient evidence" answer (no LLM call)
                                      yes ─► qa.prompts (grounded rules) ─► qa.llm (Ollama / OpenAI-compatible)
                                                     ▼
                         answer with [E#] citations + evidence table + gaps + unvalidated side notes
```

The FastAPI interface lives at `web/server.py`; Streamlit is an alternative in `app/`.
Ollama generates structured claims with evidence IDs. IDs are checked before rendering;
this validates reference syntax, not semantic support. Missing/unknown citations can
trigger a retry and a visible evidence-template fallback. Raw and final model responses,
fallback status and retrieval coverage are preserved in the answer JSON.

Relative dates use Asia/Karachi. `district_zone.csv` contains only aliases backed by
calendar zone-units text. Exact zone/province filters are intersected rather than
broadened. Failed structured queries do not fall back to unrelated PDF matches.
In the legacy stateless explorer, unsupported treatment, fertilizer, irrigation, rotation, weather
and price requests report missing evidence. The connected workflow below adds scoped guide records. Calendar details retrieve seed rates, duration and harvest dates.
Original graph-inspection CQs use mapped SPARQL queries; long text is joined from
the text index rather than expected inside the stripped structured graph.

## Knowledge labels used everywhere

| Label | Meaning | Where it comes from |
|---|---|---|
| EXPLICIT | stored triple | `rdf/instances.ttl` / `structured.nt` |
| INFERRED | derived by a named rule; premises are recoverable | `rdf/inferred.nq`, `Reasoner.premises()` |
| PREDICTED | TransE ranking, not a fact | `results/linkpred/completion_predictions.csv` |
| SOURCE TEXT | PDF passage found by keyword search (BM25) | `rdf/text_index.jsonl` |
| unvalidated archive | Q&A records shown to the user, **never** passed to the LLM | `kz:QAPair` (evidenceStatus `unvalidated-qa`) |
| GENERATED | the LLM's answer text | `qa.pipeline` |

## Retrieval intents

`planting` (calendar windows, date ordinal filter, zone → province), `varieties` / `count` (variety records,
per crop/province), `zone_varieties` (chain `varietyListedInZone` + `varietyBredBy`), `variety_details`,
`breeder_varieties`, `crop_problems`, `problem_info` (symptom → disease via `symptomOf`, `owl:sameAs`,
pathogen, resistance), `province_zones`, `control` (always reports the missing registration evidence),
`observations` (numeric indicators), `text_search` (BM25 over 429 PDF passages, fallback).


## Connected farmer decisions (v1.2)

`advisory.context` validates farmer observations; `advisory.store` persists separate SQLite sessions.
`advisory.engine` joins scoped graph records and evaluates named application policies (CR-01, VR-01/02,
DX-01, MG-01, TX-01, CF-01 and UNIT-01). These are explicit procedural decision rules, separate from
the seven OWL/RDFS materialization rules. A recommendation is a contextual application result, not an
unconditional crop-suitability truth asserted into the canonical KG.

The sequence is farm context → calendar candidates → source-listed varieties → possible symptom causes
→ scoped management information → treatment-evidence gate. Short follow-up replies resume the pending
intent. Missing data remains unknown; contradictory applicable claims are withheld as conflicting.
Tolerance is not resistance, symptom matches are not confirmed diagnoses, and no probability is invented.
Maturity preserves its time origin (e.g. after transplanting); acre conversion uses an exact factor.

Each response includes criteria, source records and a downloadable RDF/Turtle decision graph. User
context is marked user-provided; source claims are source-checked, which does not imply universal
agronomic truth. Treatment records require actual Pakistan registration and label documents, current
validity, crop/problem/stage/province matching, positive dose units and waiting interval. None are loaded.
TransE predictions remain separate and never satisfy decision or treatment criteria.

`ontology/advisory_v1_2.ttl` extends the existing schema with n-ary AdvisoryClaim records, FarmContext,
Recommendation, CriterionEvaluation, DecisionRule and TreatmentAuthorization. SHACL enforces required
provenance, scope, numeric units/time origin and authorization completeness. Date values use OWL 2
`xsd:dateTime`; source-check dates with day precision are encoded at midnight without implying an exact
check time. Application date comparisons use calendar days in Asia/Karachi.

The optional LLM receives the already computed decision. Only exact source-matched sentences enter the
new workflow explanation; other generated wording is retained for audit and replaced by cited evidence.
The original stateless explorer and LLM-only/grounded experiment retain their existing evaluation paths.
