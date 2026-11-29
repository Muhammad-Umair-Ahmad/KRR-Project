# Kisan Zindabad

Agriculture knowledge graph foundation for AI-3001 iteration one. Uses RDFLib, RDF/RDFS/OWL, Protégé, SPARQL, GraphDB and SHACL. All six supplied non-image source files are included. No image dataset is used.

Team: Muhammad Umair Ahmad (24i-2545) and Malaika Malaika (24i-2025).

## Open these first

- `Ontology/kisan_zindabad_with_data.owl`: schema and structured instances for Protégé.
- `Ontology/kisan_zindabad.owl`: small schema-only OWL/RDF/XML file.
- `Report/progress_report.md`: measured progress, issues and limitations.
- `Report/competency_questions.md`: 15 CQs and their graph/query mapping.
- `Report/demo_and_viva.md`: demonstration sequence and explanations.
- `Visualization/graph_explorer.html`: offline interactive real subgraph; open in a browser.
- `Results/graphdb_summary.json`: actual independent GraphDB query/inference results.

## Install and rebuild

Python 3.12+ is recommended. From this project directory:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/build_all.py
.venv/bin/python -m unittest discover -s tests -v
```

The delivered `.venv` is a local working environment, not part of the submission. Create a fresh environment on another computer. Processing the complete source collection normally takes a few minutes and uses several hundred MB of RAM. Generated outputs are overwritten on rebuild; original `Data` files are read only. No network or LLM is needed for the build.

`build_all.py` rebuilds ontology/schema, full RDF, source index, SPARQL queries and their JSON mapping, local inference, SHACL checks and results. It does not start external applications, import GraphDB or invoke an LLM. Finished reports and visualizations are retained as static outputs; their Word, Markdown, HTML-visualization and ZIP generators have been removed.

## Protégé

Open `Ontology/kisan_zindabad_with_data.owl` with File → Open. It contains the T-Box and structured A-Box; the much larger text archive remains in the full RDF graph. In Entities, inspect Classes, Object properties, Data properties and Individuals. Start HermiT using Reasoner → Start reasoner.

Use `Ontology/kisan_zindabad.owl` for a small schema-only view. `kisan_zindabad.ttl` is the equivalent Turtle schema. `Ontology/shapes.ttl` contains SHACL validation shapes, not ontology axioms.

The previous OWLAPI/HermiT validation output is retained in `Results/protege_owlapi_validation.txt`. To repeat the consistency check, open the OWL file in Protégé and start HermiT. The optional standalone Java validation helpers have been removed.

## GraphDB

The local project server uses `http://localhost:7200` and repository `kisan-zindabad-iteration1`.

Start GraphDB through your installed GraphDB Desktop application, or use an already running licensed server. Then import the complete explicit graph and run independent checks:

```bash
.venv/bin/python scripts/graphdb.py
```

Alternatively, use an already running licensed GraphDB instance:

```bash
.venv/bin/python scripts/graphdb.py --base http://localhost:7200
```

The importer creates a dedicated repository using `GraphDB/repository-config.ttl`, replaces its generated contents with the complete explicit schema/data snapshot, runs all 15 queries, and compares results with RDFLib. Replacement prevents repeated imports from duplicating anonymous OWL restrictions or retaining obsolete facts. It refuses a nonempty repository whose title is unrelated to Kisan Zindabad; use this repository only for generated project data. Use `--repo` for another dedicated project repository. Numeric result comparisons allow equivalent decimal lexical forms, such as 24 and 24.0.

Use ruleset **owl2-rl**. **Do not import `inferred.ttl` into GraphDB**: it must derive its own consequences. Toggle inference in the SPARQL editor, or set `infer=false` in the query API, for queries 05, 06 and 08.

The existing project database is stored in `.runtime/graphdb`. The optional custom launch scripts have been removed; the running server is unaffected. If GraphDB Desktop uses a different home folder, run the importer to recreate the project repository there. Do not open the same database home with two server processes.

The initial project server used `graphdb.connector.address=127.0.0.1` and `graphdb.health.minimal.free.storage.fatal=2` as instance settings. The latter accommodated approximately 16 GB free space falling below GraphDB's default 5% threshold, while retaining health checks and its absolute 1 GB stop. A fresh server may need sufficient free space or the same documented instance configuration. See the GraphDB configuration references in `Report/references.md`.

For another OS, start GraphDB normally and use the same importer and repository configuration. Do not run two GraphDB processes on the same port or home directory.

## Advisor commands

```bash
.venv/bin/python -m kisan.advisor plant --zone 'Central Punjab' --date 2026-11-14
.venv/bin/python -m kisan.advisor varieties --crop Wheat
.venv/bin/python -m kisan.advisor ask 'What can I sow in Central Punjab on 2026-11-14?'
.venv/bin/python -m kisan.advisor search 'wheat production Pakistan'
.venv/bin/python -m kisan.advisor search 'wheat yellow rust' --include-archive
.venv/bin/python -m kisan.advisor ask 'What can I safely spray on wheat?'
```

The advisor returns answer text, explicit source records, graph paths and limitations as JSON. Planting and variety intents execute parameter-bound SPARQL. General search retrieves lexical candidates from the complete FTS index, verifies subjects in the RDF graph and returns supporting provenance triples. It does not dynamically translate arbitrary English into SPARQL. Q&A archive retrieval is opt-in and remains labeled unvalidated.

With an existing local Ollama model:

```bash
.venv/bin/python -m kisan.advisor ask 'What can I sow in Central Punjab on 2026-11-14?' --ollama-model qwen2.5:1.5b
```

Generated wording is kept separate from graph records and flagged as an unverified summary. Unvalidated Q&A is not used for advisory LLM context. Unsupported spray requests return a missing-evidence response instead of guessing a dose or product.

## Full-data coverage and trust

All 25,410 Q&A rows, 102 calendar records, every nonempty worksheet row across both workbooks, and every physical PDF page are retained. Source hashes, cleaning rules, flags and coverage counts are in `Dataset/source_manifest.json` and `Results/data_audit.json`.

CSV source row locators are logical record numbers including the header (as in a spreadsheet), not text-file line numbers; quoted fields may contain line breaks.

Structured facts include crop-window-zone relationships, source-listed variety/breeder/status/year information and five checked report indicators. Every PDF is fully text-extracted; not every table or sentence is converted into semantic agricultural facts. PDF figures are excluded. A disease mentioned alongside a crop is a lexical co-mention, not an asserted disease-crop relationship. Historical list status is not a claim of current registration.

The current data does not support verified pesticide-label advice, disease resistance, current weather/soil suitability or validated symptom diagnosis. The source schema and evidence model allow these to be added later with suitable provenance.

## Files and reproducibility

| Folder | Contents |
|---|---|
| Data | All six original source files, unchanged |
| Dataset | Source manifest, cleaned QA JSONL, all PDF page text and complete search index |
| Ontology | OWL/RDF/XML, Turtle T-Box and SHACL shapes |
| RDF_Knowledge_Graph | Full explicit instances in Turtle/N-Triples, structured subset and separate inferred delta |
| SPARQL_Queries | 15 executable SPARQL files |
| Results | Actual RDFLib/GraphDB results, proof traces, validation, tests and advisor demonstrations |
| Visualization | Actual subgraph SVG/JSON, interactive explorer and ontology diagram |
| Report | Progress report, CQ mapping, model/URI design, inference explanations, references, team details and viva guide |
| kisan / scripts / tests | Complete source code, execution tools and regression tests |

The finished submission archive is `dist/AI3001_Iteration1_Kisan_Zindabad.zip`. It excludes environments, runtime databases/logs, licences, Git history and the removed output generators. Packaging automation has been removed. The original supplied PDFs are source documents; no image dataset files are added.

The user-supplied responsibility split is recorded in `Report/team.json`: Muhammad Umair Ahmad covers ontology and reasoning; Malaika Malaika covers RDF and SPARQL implementation. If roles change, update that file and the finished reports manually. The code and documentation were prepared with AI assistance; see `Report/references.md` and understand each part before the viva.
