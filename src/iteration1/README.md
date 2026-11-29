# Recovered Iteration 1 source

`legacy/` preserves the original Python modules recovered from the sibling
`Old code/kisan/` folder on 29 November 2026. Relative imports keep this package
separate from the current `kisan` application. The six raw source files in the
two folders have identical SHA-256 hashes. No image data is ingested.

After installing requirements and `pip install -e .`, run from the repository root:

    python -m kisan rebuild-v1
    python -m kisan build

The adapter runs ingestion in a temporary directory so legacy paths cannot
overwrite the current ontology or application. It copies the compressed instance
graph into `rdf/iteration1/` and retains the source audit in
`results/build/iteration1_raw_build.json`. It needs pypdf and openpyxl, with no
LLM or GraphDB dependency.

The original 15 competency questions and mapping are retained in
`docs/iteration1/competency_questions.md`.

Historical report, document, visualization and archive generators have been removed.
Their finished reports and visualizations remain in `docs/iteration1/`. Raw-data
ingestion and the current application, query and reasoning implementation are retained.
