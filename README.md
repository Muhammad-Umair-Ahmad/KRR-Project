# Kisan Zindabad – a knowledge-graph grounded agriculture advisor for Pakistan

AI-3001 Knowledge Representation & Reasoning · Fall 2026 · team **krr-06-kisan_zindabad** (section AI-C)
Muhammad Umair Ahmad (24i-2545) · Malaika (24i-2025)

Kisan Zindabad links what a Pakistani farmer needs to know: **what to sow and when**, **which variety**,
**what is wrong with the crop**, and **what can safely be sprayed**. The answers come from an RDF knowledge
graph built from six source files. Each answer separates stored facts, inferred facts, predicted links and
the text the LLM generated.

```
question ─► entity linking ─► SPARQL retrieval over explicit + inferred triples ─► numbered evidence
          (graph labels)      (+ TransE predictions, labelled PREDICTED)              │
                                                                                       ▼
          answer + [E#] citations + evidence table ◄── LLM (answers only from evidence; says when evidence is missing)
```

## What is in the repository

| Path | Content |
|---|---|
| `data/raw/` | The 6 original source files + `source_manifest.json` (SHA-256 hashes) |
| `data/curated/` | Iteration 2 correction and extension tables (regions, zones, crop categories, crop-protection facts), each with its source |
| `ontology/kisan_zindabad.ttl` / `.owl` | Ontology **v1.1** (39 classes, 41 object properties, 57 datatype properties). `kisan_zindabad_with_data.owl` = ontology + entity-level individuals for **Protégé** |
| `ontology/shapes.ttl` | SHACL shapes (v1.0 shapes + new ones for regions, zones, evidence records) |
| `ontology/archive/` | Iteration 1 ontology v1.0 (unchanged) |
| `rdf/instances.ttl` | Explicit knowledge graph v1.1 (311,200 triples): import into **GraphDB** |
| `rdf/iteration1/instances_v1_0.ttl.gz` | Iteration 1 graph (input of the upgrade step) |
| `sparql/queries/` | 23 SPARQL queries (15 from Iteration 1 + 8 new) |
| `src/kisan/` | All source code (build, reasoning, link prediction, QA app, evaluation) |
| `app/streamlit_app.py` | Web application |
| `eval/questions.yaml` | The 10 evaluation questions with verified expected answers |
| `results/` | Outputs: build report, inference summary, SPARQL CSVs, validation, link-prediction metrics, evaluation |
| `docs/` | Ontology changes, architecture, references, commit plan, demo script, Iteration 1 report |
| `tests/` | `pytest` regression tests |

## Prerequisites

* Python 3.10+ (tested with 3.13)
* Java 11+ (optional, only for the HermiT check in `validate`; Protégé and GraphDB bring their own Java)
* For the LLM: **Ollama** (local, free) with a model, e.g. `ollama pull qwen2.5:7b`, **or** an
  OpenAI-compatible API key (Groq, OpenAI, OpenRouter, LM Studio ...)
* Optional: Protégé 5.6 (ontology), GraphDB 10.x Free (graph store)

## Setup

```bash
git clone <repo-url> kisan-zindabad && cd kisan-zindabad
python -m venv .venv && source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install -e .
cp config/config.example.yaml config/config.yaml          # edit backend/model; never put keys in this file
```

For an API backend, put the key in an environment variable instead:
`export LLM_API_KEY=...` (Windows PowerShell: `$env:LLM_API_KEY="..."`), and set in `config/config.yaml`:
`backend: openai`, `base_url: https://api.groq.com/openai/v1`, `model: llama-3.1-8b-instant` (example).

## Data preparation and build (≈ 3–4 minutes)

```bash
python -m kisan build
```

The build runs these steps (each can also be run on its own):

| Step | Command | Output |
|---|---|---|
| Ontology v1.1 = v1.0 + `ontology/additions_v1_1.ttl` + definitions | `python -m kisan build-ontology` | `ontology/kisan_zindabad.ttl`, `.owl` |
| Upgrade the Iteration 1 graph with the curated tables | `python -m kisan upgrade` | `rdf/instances.ttl`, `rdf/structured.nt`, `rdf/text_index.jsonl`, `results/build/upgrade_report.json` |
| Symbolic reasoning with rule provenance | `python -m kisan reason` | `rdf/inferred.nq` (one named graph per rule), `results/reasoning/inference_summary.json` |
| SPARQL queries with and without inference | `python -m kisan queries` | `results/sparql/{explicit,inferred}/*.csv`, `query_summary.json` |
| SHACL + HermiT + disjointness checks | `python -m kisan validate` | `results/validation/` |
| TransE link prediction (Option A) | `python -m kisan linkpred` | `results/linkpred/` |

The Iteration 1 graph (`rdf/iteration1/instances_v1_0.ttl.gz`) was produced from `data/raw/` by the
Iteration 1 pipeline (RDFLib + openpyxl + pypdf); its scripts belong in `src/iteration1/` (see the README there).

## Run the application

```bash
ollama serve &                                    # if you use Ollama
python -m kisan ask "Who bred cotton variety CRIS-467 and which disease is it resistant to?"
python -m kisan ask "Which crops can be sown on 7 June in Punjab?" --mode both    # LLM-only vs grounded
python -m kisan chat                              # interactive, graph loaded once
streamlit run app/streamlit_app.py                # web app at http://localhost:8501
```

Without any LLM you can still test retrieval with `KZ_LLM_BACKEND=offline` (the answer is then a fixed
template built from the evidence. It is **not** an LLM answer and must not be reported as one).

## Evaluation and explainability

```bash
python -m kisan eval        # 10 CQs, LLM-only (A) vs KG-grounded (B), same model + settings
python -m kisan explain     # 4 explainability examples with rule premises
pytest -q                   # 10 regression tests
```

`results/eval/<model>/comparison.md` gives the table required by the brief. The automatic verdict is only a
first pass. Review every row by hand in `manual_review.csv` (correctness, hallucinated or unsupported
claims) and report the reviewed scores.

## GraphDB and Protégé (viva)

* **Protégé:** open `ontology/kisan_zindabad_with_data.owl`, then Reasoner → HermiT → Start reasoner.
  Inferred types such as `Barley a Crop` appear in yellow.
* **GraphDB:** create a repository with ruleset **OWL2-RL (optimized)**. Import `ontology/kisan_zindabad.ttl`
  and `rdf/instances.ttl`, but **not** `rdf/inferred.nq`, because GraphDB must infer it itself. Run the
  queries in `sparql/queries/` and switch "Include inferred data" off and on: queries 05, 06, 08, 17, 18, 21
  and 22 return 0 rows without inference.

## Key results (this build)

* Region fix: KP variety records 183 → 319. Every one of the 1,267 records keeps its raw region text, and
  33 rows whose "region" cell holds an organisation name stay unresolved instead of being guessed.
* 61 crop-protection facts, each with a `ProtectionEvidence` record: 37 dataset labels, 18 Year Book
  pages, 6 FAO/USDA references.
* Reasoner: 61,981 inferred triples from 7 rules; 0 disjointness and 0 functional-property violations.
  HermiT is consistent (3,289 individuals) and SHACL conforms.
* TransE, 3 seeds, held-out links: region MRR 0.915 vs 0.768 for the frequency baseline;
  breeder MRR 0.374 vs 0.150.

## Limitations

The graph has no Pakistan pesticide-registration, dose or growth-stage source, so spray questions are
answered "insufficient evidence". Disease terms are name-level: the same name on two crops can involve
different pathogens. Some calendar variety names have spelling twins (e.g. `AS 2002` / `AS-2002`).
Link predictions are plausibility rankings, not facts. For example, potato variety Cerata is predicted for
Punjab, but the official 2026 PBRR list gives Gilgit-Baltistan.

## Credits

Code and documentation were prepared with AI assistance (Claude, Anthropic; Iteration 1 also used Codex) and
reviewed by the team. External resources are listed in `docs/references.md`.
