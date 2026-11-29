# Kisan Zindabad website

A local website on top of the same knowledge graph and QA pipeline as `python -m kisan ask`.

    python -m pip install -r requirements.txt
    python -m pip install -e .
    python web/server.py                 # from the repository root; http://localhost:8000

Pages: **Ask** (grounded answer + colour-coded evidence, rules, gaps, queries, prompt),
**Compare with plain AI** (LLM-only vs grounded), **Sowing planner** (crop-calendar windows for a date,
no LLM call), **Inside the graph** (live counts, inference rules, TransE results, evaluation).

Shareable links: `/?q=your question`, `/?compare=your question`, `/?date=2026-06-07&province=Punjab`.
API docs: http://localhost:8000/api/docs

The website uses the root configuration, graph files and dependency list. There
is no separate website project or duplicate requirements file. Health checks
distinguish a loaded graph from a missing/unreachable Ollama model. The planner
validates dates and known crop/province filters and never calls the LLM.
