# Kisan Zindabad website

A local website on top of the same knowledge graph and QA pipeline as `python -m kisan ask`.

    pip install fastapi uvicorn          # once
    python web/server.py                 # then open http://localhost:8000

Pages: **Ask** (grounded answer + colour-coded evidence, rules, gaps, queries, prompt),
**Compare with plain AI** (LLM-only vs grounded), **Sowing planner** (crop-calendar windows for a date,
no LLM call), **Inside the graph** (live counts, inference rules, TransE results, evaluation).

Shareable links: `/?q=your question`, `/?compare=your question`, `/?date=2026-06-07&province=Punjab`.
API docs: http://localhost:8000/api/docs
