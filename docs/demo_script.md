# Live KRR demo — instructor announcement, 29 November 2026

Run on the configured laptop. A recording is optional backup and cannot replace live execution.
Do not claim that local RDFLib results are GraphDB results. Keep this guide, the current TBox/ABox
model and original competency questions open. Allow time for the instructor's question and query edit.

## Before the viva

### GraphDB: exactly what to open

1. Start **GraphDB Desktop**, then open **http://localhost:7200** in Chrome.
2. Once the low-disk-space error is resolved, run the following from this repository root:

   ```bash
   .venv/bin/python scripts/graphdb.py --repo kisan-zindabad-demo-20261129-live
   ```

   This creates the project repository with OWL2-RL reasoning, imports the ontology and full
   source instance graph, and executes all 29 main queries with inference off/on. Wait for
   successful completion and inspect `results/graphdb/summary.json`. If that repository is
   already nonempty, select it for the demonstration; use a fresh repository ID for a new import.
3. In Workbench, click **Choose repository** and select **kisan-zindabad-demo-20261129-live**.
   The existing HealthKG and HPFanfic repositories belong to other projects.
4. Open **SPARQL**, paste a query from the files below and execute it. Explain the bindings
   while they are visible. Keep this checkout open in your editor for runtime query changes.

| Order | Query file | What to explain |
|---|---|---|
| 1 | `sparql/demo/00_explicit_triple_count.rq` | Disable inference: 313,691 explicit triples including schema, comfortably above 500. |
| 2 | `sparql/demo/01_source_row.rq` | Compare raw workbook row 3 with Wheat, Upland Balochistan, 15 September–30 November and 110 kg/ha. |
| 3 | `sparql/demo/02_source_neighborhood.rq` | Inspect a small connected RDF neighborhood around that row; it is an excerpt of the full repository. |
| 4 | `sparql/queries/02_calendar_variety_breeder.rq` | Multi-hop join from planting window to variety, variety record and breeder, including workbook row numbers. |
| 5 | `sparql/demo/03_wheat_inferred_crop.rq` | Toggle inference: Wheat's Crop type follows from its stored CerealCrop type and subclass axiom. |
| 6 | `sparql/queries/05_inferred_has_variety.rq` | Toggle inference: inverse-property links appear. |
| 7 | `sparql/queries/17_punjab_wheat_varieties_chain.rq` | Property-chain results; show the premises in the conceptual model. |
| 8 | `sparql/queries/01_planting_on_june_7.rq` | Date filtering; edit the query live if requested. |

For visual exploration, inspect the resource
`https://w3id.org/kisan-zindabad/resource/calendar/row-0003` and its crop, zone, source and raw-row
links. Avoid displaying every triple at once. Keep **Include inferred** off when counting stored
assertions and toggle it deliberately for the inference examples. The importer never uploads the
local inferred delta as explicit facts.

**Setup is currently blocked:** the latest repository-creation attempt returned HTTP 400 with
3.5% free disk space (16 GB). Free disk space before retrying. Workbench being open does not mean
the project repository exists. The current project has not yet been loaded into GraphDB.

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

### Latest laptop rehearsal

The latest local rehearsal regenerated 62,104 inferred triples and executed all 29 query files
with inference off/on. The multi-hop calendar/variety/breeder query returned 23 rows. The application
at `http://localhost:8000` reported the configured Ollama model available. Two live session requests
returned a source-cited stripe-rust possibility and an explicit missing-authorization response for a
fungicide dose; full responses and RDF traces are in `results/demo/live_application_check.json`.
The symptom response did not directly state the requested causal organism, so demonstrate that
omission honestly and inspect the graph evidence or use a focused follow-up.

GraphDB Workbench opened at `http://localhost:7200`, but a new isolated repository was rejected
with HTTP 400: critically low disk space, 3.6% free (16 GB). No current import completed.
Protégé's current OWL file was selected, but the native window became unavailable before load
and classification could be verified. Reopen and classify it before presenting.

The checked checkout HEAD was `638b4e7a14a7148d994617abda1e5918b3c30c89`; this identifies the
rehearsal base, **not a confirmed submitted commit**. Regenerated evidence creates local changes.
Confirm the actual submitted/pushed revision, instructor access and each member's contribution.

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
