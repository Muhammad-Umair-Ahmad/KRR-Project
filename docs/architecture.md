# Architecture

```
 data/raw (6 files) ──Iteration 1 pipeline──► rdf/iteration1/instances_v1_0.ttl.gz
                                                     │
 data/curated/*.csv ──────────── kisan.build.upgrade_kg ──► rdf/instances.ttl (explicit, GraphDB)
                                                     │          rdf/structured.nt, rdf/text_index.jsonl
 ontology/archive v1.0 + additions_v1_1.ttl ─ kisan.build.ontology ─► ontology/kisan_zindabad.ttl/.owl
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
