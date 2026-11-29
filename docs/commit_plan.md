# Commit plan: 8 parts over 4 days (Tue 24 – Fri 27 Nov 2026)

Rules from the brief: one shared repository, **each member commits from their own GitHub account**, descriptive
messages, real history (no single bulk upload). Before committing a part, run its check command and make
sure you can explain every file in it. The viva checks each person's own code.

Setup once (Malaika):
```bash
git init kisan-zindabad && cd kisan-zindabad      # or clone the empty GitHub repo
git config user.name "<your name>" && git config user.email "<your GitHub email>"
git branch -M main && git remote add origin https://github.com/<user>/kisan-zindabad.git
```
Add Umair as a collaborator (Settings → Collaborators) and the instructor (ask Ms. Mehreen for her GitHub username).
Umair then runs `git clone`, sets his own `user.name` / `user.email`, and does `git pull` before each of his parts.

| Day | Part | Owner | Files | Check before commit | Commit message |
|---|---|---|---|---|---|
| Tue 24 | 1 | Malaika | `.gitignore`, `README.md`, `requirements.txt`, `pyproject.toml`, `data/raw/`, `rdf/iteration1/`, `sparql/queries/01–15`, `results/iteration1/`, `docs/iteration1/`, `ontology/archive/` | files open; no `.env` / keys | `Add Iteration 1 sources, ontology v1.0, RDF graph and SPARQL queries` |
| Tue 24 | 2 | Umair | `src/iteration1/` (his original scripts), `ontology/additions_v1_1.ttl`, `src/kisan/__init__.py`, `src/kisan/common.py`, `src/kisan/build/ontology.py`, `ontology/kisan_zindabad.ttl/.owl`, `ontology/shapes.ttl`, `docs/ontology_changes.md` | `python -m kisan build-ontology`; open the .owl in Protégé | `Ontology v1.1: provinces, disjointness, crop categories, property chains, crop-protection module` |
| Wed 25 | 3 | Malaika | `data/curated/` (all CSVs + README), `src/kisan/build/upgrade_kg.py`, `src/kisan/build/validate.py`, `rdf/instances.ttl`, `results/build/`, `results/validation/`, `ontology/kisan_zindabad_with_data.owl` | `python -m kisan upgrade` then `validate` (KP 183 → 319, SHACL conforms) | `Fix region/zone mapping, add crop categories and sourced crop-protection facts; SHACL + HermiT checks` |
| Wed 25 | 4 | Umair | `src/kisan/reasoning/__init__.py`, `src/kisan/reasoning/symbolic.py`, `src/kisan/sparql_runner.py`, `sparql/queries/16–23`, `results/reasoning/`, `results/sparql/` | `python -m kisan reason` then `queries` (7 queries need inference) | `Add rule-provenance reasoner (RDFS/OWL 2 RL) and 8 new SPARQL queries incl. multi-hop` |
| Thu 26 | 5 | Umair | `src/kisan/reasoning/linkpred.py`, `results/linkpred/` (no `.npz`) | `python -m kisan linkpred` (TransE beats both baselines) | `Add TransE link prediction with held-out evaluation, baselines and labelled predictions` |
| Thu 26 | 6 | Malaika | `src/kisan/qa/` (all), `src/kisan/__main__.py`, `config/config.example.yaml`, `app/streamlit_app.py`, `docs/architecture.md` | `python -m kisan ask "..."` with Ollama; `streamlit run app/streamlit_app.py` | `Add KG-grounded QA app: entity linking, SPARQL retrieval, evidence/provenance, insufficient-evidence handling` |
| Fri 27 | 7 | both (Malaika commits code, Umair commits reviewed results) | `src/kisan/eval/`, `eval/questions.yaml`, `results/eval/<model>/`, `results/explainability/<model>/` | `python -m kisan eval` + `explain` with the real LLM; fill `manual_review.csv` | `Add LLM-only vs KG-grounded evaluation on 10 CQs and explainability examples` / `Add manually reviewed evaluation verdicts` |
| Fri 27 | 8 | Malaika | `tests/`, `docs/references.md`, `docs/commit_plan.md`, `docs/demo_script.md`, final README numbers | `pytest -q` (10 passed); fresh clone + `python -m kisan build` | `Add tests, references and demo script; finalise README` |

After part 8: `git tag -a v2-final -m "Iteration 2 submission" && git push --follow-tags`, then copy
`git rev-parse v2-final` (the commit hash) into the report. Don't push after that, or the hash in the report
is no longer the latest commit.
