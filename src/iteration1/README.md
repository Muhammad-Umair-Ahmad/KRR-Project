# Iteration 1 build scripts (to be added by Muhammad Umair Ahmad)

The Iteration 1 graph `rdf/iteration1/instances_v1_0.ttl.gz` was built from `data/raw/` with the team's
Iteration 1 pipeline (RDFLib + openpyxl + pypdf, 11 unittest tests, `ValidateOntology.java` for OWLAPI/HermiT).
Those scripts live on the Iteration 1 machine and are **not** in the submitted Iteration 1 ZIP.

Copy them here unchanged (for example `build_kg.py`, `test_pipeline.py`, `ValidateOntology.java`) and commit
them, so that the repository contains the complete source code from raw data to the final graph:

    raw files --(src/iteration1)--> instances_v1_0.ttl --(python -m kisan upgrade)--> rdf/instances.ttl
