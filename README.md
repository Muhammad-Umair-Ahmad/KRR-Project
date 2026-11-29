# Kisan Zindabad

Knowledge-graph grounded agriculture advisor for Pakistan, AI-3001 KRR, Fall 2026.
Team: Muhammad Umair Ahmad (24i-2545) and Malaika (24i-2025), AI-C.
Repository: https://github.com/Muhammad-Umair-Ahmad/KRR-Project

The app retrieves source-backed agriculture facts, applies symbolic reasoning, and asks a local or
API-hosted language model to explain the evidence. It shows stored facts, inferred facts, predictions,
source passages and generated wording separately. Optional tomato/potato leaf photos contribute separate, unverified model predictions; they never become source facts.

## What it can answer

- Source-listed sowing windows by crop, date, province or agro-ecological zone.
- Seed rates, growing periods and harvest windows already present in the crop calendar.
- Variety listings, breeders, release/registration years and province counts.
- Calendar-to-variety-workbook joins, crop-specific symptom differentials, scoped resistance and maturity facts.
- Persistent farm context with follow-ups, explainable candidates, exclusions and unknown/conflicting evidence.
- Wheat, rice and cotton planning in Punjab and Sindh; health investigations also cover tomato and potato.
- Ranked possible causes, explicit negative/unknown observations, adaptive follow-ups and resumable field cases.
- English, Roman Urdu and Urdu vocabulary; optional local CPU image assistance for tomato/potato.
- Historical report indicators and source passages, with provenance.
- All 15 original competency questions through graph retrieval and mapped SPARQL queries.

District names are accepted only for the 23 cities/districts explicitly named in calendar zone descriptions;
answers remain zone-level. Missing locations prompt clarification. ISO dates, English month names,
“today”/“tomorrow” in Asia/Karachi, and a small Roman Urdu vocabulary are supported.

The connected advisor provides scoped irrigation/fertilizer principles and a small set of nonchemical
management and rotation records. Farm-specific numerical schedules, verified spray products/doses,
current weather and current market prices remain unsupported and report missing evidence. Historical variety lists
are not proof of current registration or farm suitability. This is a bounded advisory prototype: it is not
yet demonstrated to answer most arbitrary farmer questions. See [capabilities and next work](docs/project_status.md).

For a photo check, open `/chat`, select **Check a leaf photo**, choose Tomato or Potato, and upload a clear leaf close-up. The app runs the local classifier and automatically adds a graph-backed assessment and follow-up to the conversation. Model predictions remain separate from verified source records.

See [the crop-doctor workflow and verification limits](docs/crop_doctor.md) for the new diagnosis, language, image and ontology modules.

For the live viva, use the [demo guide](docs/demo_script.md), [current TBox/ABox design](docs/krr_model.md), and [fresh KRR evidence](results/demo/preflight.md). Run `python scripts/demo_preflight.py` to regenerate the source trace and three checked inference proofs. The full 313,691-triple import and all 29 queries have passed in GraphDB; see [the current load status](exports/graphdb/load-status.json) and [server results](results/graphdb/summary.json).

## Setup

Python 3.10+; Java is optional for HermiT. The redesigned React frontend requires Node.js 22.12+ and npm. From this repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install -e .
cp config/config.example.yaml config/config.yaml
```

For tomato/potato photo checks, download the pinned local classifier once:

```bash
python scripts/fetch_crop_model.py
```

The ONNX weights are ignored by Git. The downloader verifies their checksum; install the
image dependencies from `requirements.txt` (or the `image` extra) before running photo checks.

The requirements include the CLI, FastAPI website, Streamlit, raw-data ingestion, tests and optional OWL
validation. For a minimal installation, use `pip install -e .` and select extras `web`, `app`, `ingest`, `owl`, `dev`, `image`.
The project uses local data paths; run from this checkout with an editable installation.

Install Ollama separately and pull the model named in your config, for example:

```bash
ollama pull qwen2.5-coder:3b
ollama serve                       # only if the Ollama application is not already serving
```

The model must actually be installed. The website health indicator reports a missing model or unreachable
Ollama service. Change `llm.model` for another local model. For an OpenAI-compatible provider, set
`backend: openai`, its `base_url` and `model`, and put the key in `LLM_API_KEY`; keys do not belong in YAML.
`config/config.yaml` is ignored by Git. `KZ_LLM_BACKEND` and `KZ_LLM_MODEL` override model settings.
The locally verified default is the installed 3B model. Qwen 7B was also downloaded, but its full live
comparison did not complete; its partial diagnostic output is not a completed evaluation or accuracy claim.

## Run

```bash
npm --prefix web/frontend ci                  # first frontend setup
npm --prefix web/frontend run build           # optional manual production build
python web/server.py                           # http://localhost:8000, API docs /api/docs
streamlit run app/streamlit_app.py              # alternative teaching/demo UI
python -m kisan ask "What seed rate does wheat need in Central Punjab?"
python -m kisan chat
python -m kisan farm "What can I grow?" --province Punjab --date 2026-06-07
python -m kisan ask "Which crops can be sown on June 7 in Punjab?" --mode both
```

The CLI checks a source fingerprint and rebuilds the frontend when the checkout changes. After a pull or branch switch, restart `python web/server.py` and reload the browser. This prevents ignored `web/dist` assets from showing an older dashboard. Direct `uvicorn` startup bypasses this build check; build manually first.

The React website opens with five native-scroll growth chapters and a real-time 3D soil-to-harvest diorama, and a separate chat.
The intro has no shared header or footer; its final **Open Kisan Assistant** button opens the separate **Kisan Assistant** at `/chat`: save your location/date/water supply, choose a crop,
explore varieties, describe symptoms and inspect management evidence. The root URL always opens the full-screen intro. Direct `/chat` links remain available;
`/?welcome=1` also replays the welcome. The chat page has its own animated 3D garden with pause/reduced-motion
controls. Follow-up questions reuse saved
context. Sources, why/why-not criteria and downloadable decision RDF are included. The local session
is stored in `.runtime/advisory.sqlite3`; the browser retains only its opaque session ID. Reset removes
that session and its history. This is a local demo, without multi-user authentication.

The full-screen Research lab at `/explorer` includes Knowledge overview, Evidence search, Model comparison, Sowing planner and Rule workbench, with sidebar and mobile navigation. Its overview separates live graph coverage from saved validation and experiment results.
The complete React/Tailwind/Three.js/GSAP implementation and development instructions are in
[web/frontend/README.md](web/frontend/README.md). Without a frontend build, the server serves the earlier UI. The connected advisor
and planner can run without an LLM. Chat enables **Use AI answers** by default: the configured model
answers conversationally, uses retrieved graph evidence where available, and can add labelled general
guidance when graph coverage is missing. Generated answers are not semantically verified; computed
graph candidates, criteria, sources and RDF traces remain separate. Turn the checkbox off for
deterministic graph results. Missing live weather/prices and treatment authorizations remain explicit. If a diagnostic observation has no matching graph profile, the app retains the model attempt for review and displays evidence with clarification instead of accepting a generated cause for that observation.
Month requests such as September 2027 retain their year and match any overlapping calendar window;
they do not silently use the saved day or claim future weather suitability. `KZ_LLM_BACKEND=offline` enables an explicitly labelled evidence template for tests; it must
not be reported as an LLM experiment. Ollama grounding uses structured claim/citation output; citation
checks verify evidence IDs, not semantic entailment. Invalid citations can trigger a visible evidence-template
fallback. Raw model responses and the displayed answer remain separate in JSON results.

## Rebuild and verify

All six raw files and the original ingestion source are present. No sibling folder is required at runtime.

```bash
python -m kisan rebuild-v1       # raw files -> compressed Iteration 1 graph; needs pypdf
python -m kisan build            # ontology -> upgrade -> reason -> queries -> validate -> TransE
python -m pytest -q
python scripts/audit_app.py      # declared farmer-question sample; retrieval coverage, not LLM accuracy
```

The recovered ingestion runs in a temporary directory, retaining the v1.0 graph and source audit. Its
rebuild was checked against the previous snapshot: 308,064 triples, with no added or missing triples.
The current graph contains 312,852 explicit instance triples; the app loads 199,414 structured/schema
triples and 62,104 inferred triples. It includes 99 crops, 1,346 varieties, 1,267 variety records, 102 calendar
windows, 17 zones, 429 PDF passages and 25,410 unvalidated Q&A records.

Build commands can also run separately: `build-ontology`, `upgrade`, `reason`, `queries`, `validate`, `linkpred`.
SHACL/HermiT results are in `results/validation/`; HermiT is optional and a skipped check is recorded as such.

## Evaluation and explainability

```bash
python -m kisan eval                              # ten verbatim original Iteration 1 CQs
python -m kisan eval --questions eval/extended_questions.yaml  # additional farmer-facing cases
python -m kisan explain                           # four evidence/reasoning examples
python -m kisan eval-journey                      # 30 authored rule-workflow cases
python scripts/check_advisory_sources.py           # checked-in snapshot hash integrity
```

Evaluation uses the same model/settings for LLM-only and grounded conditions. Results are stored under
`results/eval/<model>/<question-set>/`, with raw responses, expected facts, comparison CSV/Markdown and
blank human-review verdicts. Automatic substring checks are suggestions, not final correctness. Template
fallbacks and deterministic refusals are counted separately from actual grounded LLM answers. Older flat
result folders are historical experiments with the former question set and code, not current performance.

The new farmer-workflow benchmark is saved separately in `results/farmer_journeys/`. It reports
fixture agreement, retrieval, completeness, citation/provenance coverage and refusal behavior separately.
All 30 authored cases currently match their fixtures; this is regression coverage, not an estimate of
unseen farmer-question accuracy. Independent agronomic and semantic review remain pending.

## Protégé and GraphDB

Open `ontology/kisan_zindabad_with_data.owl` in Protégé and run HermiT. Import
`ontology/kisan_zindabad.ttl` and `rdf/instances.ttl` into GraphDB with OWL2-RL. Never import
`rdf/inferred.nq` as explicit facts: GraphDB should derive its own conclusions.

The complete self-contained import file is [exports/graphdb/kisan_zindabad_full.ttl](exports/graphdb/kisan_zindabad_full.ttl), containing 313,691 explicit triples (ontology plus source data). Its SHA-256 and round-trip validation are in the adjacent manifest. Recreate it with `python scripts/export_graphdb.py`.

For a fresh GraphDB installation:

```bash
python scripts/graphdb.py --repo kisan-zindabad --rdf exports/graphdb/kisan_zindabad_full.ttl
```

For an already loaded repository, select the ID recorded in `exports/graphdb/load-status.json` in Workbench and open **SPARQL**. The importer protects nonempty repositories; `--replace` is an explicit replacement operation for a project repository. The latest server query results are in `results/graphdb/`; older Iteration 1 results remain under `results/iteration1/`. GraphDB's full OWL2-RL closure can differ from the application's documented rule subset.

## Repository map

| Path | Purpose |
|---|---|
| `src/kisan/` | Current build, rules, TransE, retrieval, prompts, evaluation and CLI |
| `src/iteration1/` | Recovered original ingestion and legacy source, plus rebuild adapter |
| `web/frontend/`, `web/server.py`, `web/static/`, `app/` | React frontend, FastAPI API, preserved research UI and Streamlit |
| `data/raw/`, `data/curated/` | Six unchanged sources and traceable correction/extension tables |
| `ontology/`, `rdf/` | Current schema, SHACL, explicit data, separate inferred delta and text index |
| `sparql/queries/` | 29 executable query files |
| `results/` | Actual build, reasoning, validation, prediction and evaluation outputs |
| `docs/iteration1/` | Original CQs/mapping, reports, URI/model documentation and visualizations |
| `docs/briefs/` | User-supplied project and Iteration 2 briefs |
| `docs/competency_questions.md` | Original 15 CQs mapped to the consolidated query paths |
| `docs/consolidation_manifest.json` | Recovered files, duplicate handling and excluded generated bundles |
| `docs/requirements_checklist.md` | Implementation evidence and remaining submission work |

The sibling `Old code` folder is retained as an untouched backup. Duplicate raw data, nested submission
ZIPs, redundant historical CSVs and the duplicate website dependency list are not copied into this repo.
Local virtual environments/runtime databases are ignored and retained locally.

Code and documentation use AI assistance. Methods and data references are in `docs/references.md`.
Team members must review, understand and defend their own contributions; no retrospective contribution
history or submission claims are manufactured.
