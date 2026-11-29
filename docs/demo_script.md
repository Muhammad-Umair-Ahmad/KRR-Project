# Live KRR demo — instructor announcement, 29 November 2026

Run on the configured laptop. A recording is optional backup and cannot replace live execution.
Do not claim that local RDFLib results are GraphDB results. Keep this guide, the current TBox/ABox
model and original competency questions open. Allow time for the instructor's question and query edit.

## Before the viva

```bash
source .venv/bin/activate
python -m kisan validate
python scripts/check_owl_profile.py  # full OWL2-DL profile; installed Protégé + JDK
python -m kisan reason
python -m kisan queries
python scripts/demo_preflight.py
python web/server.py
```

Read `results/demo/preflight.md` for checked source cells and three inference proof trees. The JSON
contains the audited commit, graph scopes and full schema inventory. Check the submitted revision live:

```bash
git rev-parse HEAD
git status --short
git remote -v
```

Protégé: open `ontology/kisan_zindabad_with_data.owl` (entity-level ABox plus current ontology), inspect
Classes/Object properties/Individuals, select HermiT and run the reasoner. The smaller schema-only file
is `ontology/kisan_zindabad.owl`. Protégé is a separate desktop dependency; Python HermiT validation
is evidence of a consistency check, not proof that you have performed the UI demo.

GraphDB: start GraphDB Desktop, open `http://localhost:7200`, and import into a new dedicated repository:

```bash
python scripts/graphdb.py --repo kisan-zindabad-demo-20261129
```

The importer sends `ontology/kisan_zindabad.ttl` plus `rdf/instances.ttl`, never `rdf/inferred.nq`.
It creates an OWL2-RL repository, runs the query suite with infer=false/true, and records actual
GraphDB results in `results/graphdb`. Existing nonempty repositories are protected. Choose a new ID
for a rerun instead of replacing somebody else's work.

**Current local blocker:** GraphDB 11.5.1 starts, but refuses repository creation because the disk
has only about 3.7% free space (16 GB). Free enough disk space to clear GraphDB's own threshold,
then rerun the importer. Do not disable the protection or claim the legacy GraphDB outputs are current.
See `results/demo/graphdb_status.json`. No current GraphDB import has passed yet.

## Demonstration order

1. **Problem and competency questions.** Explain fragmented crop-calendar, variety and health advice
   for Pakistani farmers. Open `docs/iteration1/competency_questions.md` and the ten verbatim questions
   in `eval/questions.yaml`. Distinguish source-listed planting windows from weather suitability.
2. **Conceptual model in Protégé.** Use `docs/krr_model.md`. Show the Crop hierarchy, SeedVariety,
   PlantingWindow, VarietyRecord, source provenance, an inverse and a property-chain axiom. Explain
   the difference between the TBox, canonical ABox and session decision graphs.
3. **Source to graph in GraphDB.** Open `data/raw/Crop_Calendar_Data_All.xlsx`, sheet
   `Crop Calendar Data`, row 3. Show Wheat, bread / Upland Balochistan / start 15 September /
   end 30 November / 110 kg/ha. Compare `results/demo/source_trace.ttl`: the planting-window IRI,
   its crop, zone, typed date literals, `rawRow`, `sourceRow` and `recordOf` source. The full
   instance graph has 312,852 triples; the ontology adds 839. The small trace is an excerpt.
4. **Live SPARQL.** Run the examples below in GraphDB, changing a label or date when asked.
   Keep all 29 files in `sparql/queries` available. Show the actual bindings, not only a screenshot.
5. **Fresh reasoning and three inferred facts.** Run `python scripts/demo_preflight.py` live.
   Show (a) Wheat rdf:type Crop from CerealCrop/subClassOf; (b) Wheat hasVariety Dharabi-11
   from varietyOf/inverseOf; (c) a variety's varietyBredBy link through describedBy/bredBy.
   The output recursively checks premises and proves each conclusion is absent from the full
   explicit graph. Explain that the derived delta is persisted separately in named rule graphs.
6. **Application and unseen question.** Open `/chat`, enter the instructor's question, expand sources
   and technical reasoning, and show the source/rule path. Try wheat yellow stripes, then a short
   follow-up. It produces possible causes, not a confirmed diagnosis. Ask for a registered fungicide
   and dose: missing authorization evidence must yield an explicit gap, without an invented product.
   If an unseen question is unsupported, show that boundary honestly. Optional photos are experimental
   Tomato/Potato classifier outputs, kept separate from verified graph claims.
7. **All ten A/B results and error discussion.** Open
   `results/eval/ollama_qwen2.5-coder_3b/questions/comparison.md`, full `comparison.csv` and
   `raw_answers.jsonl`. Model/settings are identical within the saved run. The automatic scores
   are 0/10 vs 3/10, not final human accuracy. Use `results/demo/comparison_review.md` to discuss
   omission, breeder overgeneralization and counting errors despite valid citations. Team-reviewed
   verdicts in `manual_review.csv` remain to be completed; never present citations as proof of truth.
8. **Repository and individual viva.** Show README setup, shared remote, final submitted hash and
   each member's actual contribution. Every member should explain a class/property design choice,
   a source-to-RDF mapping, a query, one inference and an application limitation. Do not invent history.

## Queries to keep ready

| File | Demonstration |
|---|---|
| `01_planting_on_june_7.rq` | Date interval filtering; edit the ordinal/date condition live |
| `02_calendar_variety_breeder.rq` | Multi-hop join across calendar → variety ← record → breeder |
| `04_variety_counts.rq` | COUNT DISTINCT and GROUP BY; distinguish groups from variety totals |
| `05_inferred_has_variety.rq` | Inverse property; explicit zero vs inferred nonzero |
| `06_inferred_cereal_crops.rq` | Subclass typing; eight cereal crops |
| `11_pdf_provenance.rq` | Passage → page → document provenance |
| `16_zones_transitively_in_pakistan.rq` | Transitivity; explain the few explicit vs derived answers |
| `17_punjab_wheat_varieties_chain.rq` | Property chains; explicit zero vs inferred nonzero |
| `24_scoped_advisory_provenance.rq` | Scoped crop claims and source evidence |
| `26_crop_diagnostic_profiles.rq` | Diagnostic symptom claims |

`27_diagnostic_trace.rq` runs against a downloaded runtime decision Turtle graph. It intentionally has
zero answers on the canonical source graph, where no farmer session is stored. GraphDB's complete
OWL2-RL closure can differ from the application's documented rule subset; do not demand identical
inferred totals. Compare selected entailments and explicit import counts instead.
