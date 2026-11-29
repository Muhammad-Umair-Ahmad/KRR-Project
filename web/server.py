"""Kisan Zindabad website – a local web server on top of the knowledge-graph QA pipeline.

Run (from the project folder, virtual environment active):
    python web/server.py                # then open http://localhost:8000
    python web/server.py --port 8080    # another port

It uses exactly the same code as `python -m kisan ask`: entity linking, SPARQL retrieval over the
explicit + inferred graph, TransE predictions (labelled), and the LLM set in config/config.yaml.
"""
from __future__ import annotations

import argparse
import json
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fastapi import FastAPI, HTTPException                      # noqa: E402
from fastapi.responses import FileResponse                       # noqa: E402
from fastapi.staticfiles import StaticFiles                      # noqa: E402
from pydantic import BaseModel                                   # noqa: E402
from rdflib.namespace import RDF, RDFS                           # noqa: E402

from kisan.common import KZ, RESULTS                             # noqa: E402
from kisan.qa.linker import MONTHS                               # noqa: E402
from kisan.qa.pipeline import KisanQA                            # noqa: E402

STATIC = Path(__file__).resolve().parent / "static"
app = FastAPI(title="Kisan Zindabad", docs_url="/api/docs")
_lock = threading.Lock()          # rdflib graphs are not safe for concurrent queries
_qa: KisanQA | None = None

EXAMPLES = [
    "Which crops can be sown on 7 June in Punjab?",
    "Who bred the cotton variety CRIS-467 and which disease is it reported to be resistant to?",
    "My wheat leaves show yellow stripes. Which disease could it be and what organism causes it?",
    "Which wheat varieties does the crop calendar recommend for the Pothowar region, and who bred them?",
    "How many wheat varieties are listed for Khyber Pakhtunkhwa?",
    "Which diseases affect tomato?",
    "In which province is potato variety Cerata listed?",
    "Which fungicide should I spray on wheat for yellow rust and at what dose?",
]


def qa() -> KisanQA:
    global _qa
    if _qa is None:
        _qa = KisanQA()
    return _qa


class AskIn(BaseModel):
    question: str
    mode: str = "grounded"          # grounded | llm_only


class SowIn(BaseModel):
    month: int
    day: int
    province: str | None = None
    crop: str | None = None


def _json(path: Path):
    return json.loads(path.read_text()) if path.exists() else None


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/api/health")
def health():
    q = qa()
    return {"ok": True, "llm": q.llm.name, **q.kg.stats()}


@app.get("/api/examples")
def examples():
    return EXAMPLES


@app.get("/api/options")
def options():
    """Values for the planner drop-downs, read from the graph."""
    q = qa()
    g = q.kg.g
    provinces = sorted({q.kg.label(p) for p in g.subjects(RDF.type, KZ.Province)})
    crops_with_windows = sorted({q.kg.label(g.value(w, KZ.forCrop)) for w in g.subjects(RDF.type, KZ.PlantingWindow)})
    return {"provinces": provinces, "crops": crops_with_windows}


@app.post("/api/ask")
def ask(body: AskIn):
    if not body.question.strip():
        raise HTTPException(400, "Please type a question.")
    if body.mode not in ("grounded", "llm_only"):
        raise HTTPException(400, "mode must be grounded or llm_only")
    with _lock:
        try:
            return qa().ask(body.question.strip(), body.mode).to_dict()
        except Exception as e:                       # LLM not running, timeout ...
            raise HTTPException(502, f"{type(e).__name__}: {e}. Is Ollama running? (see config/config.yaml)")


@app.post("/api/sowing")
def sowing(body: SowIn):
    """Planner: crop-calendar windows that cover a date (retrieval only, no LLM call)."""
    month = list(MONTHS)[body.month - 1].title()
    q = f"Which crops can be sown on {body.day} {month}"
    if body.crop:
        q = f"When can {body.crop} be sown on {body.day} {month}"
    if body.province:
        q += f" in {body.province}"
    with _lock:
        r = qa().retriever.retrieve(q + "?", max_evidence=60)
    return {"question": q + "?", "links": r.links.to_dict(qa().kg), "gaps": r.gaps,
            "evidence": [e.to_dict() for e in r.evidence], "queries": r.queries}


@app.get("/api/graph")
def graph_stats():
    q = qa()
    g = q.kg.g
    count = lambda c: len(set(g.subjects(RDF.type, KZ[c])))
    return {
        "stats": q.kg.stats(),
        "llm": q.llm.name,
        "classes": {c: count(c) for c in ("Crop", "SeedVariety", "VarietyRecord", "PlantingWindow", "AgroEcologicalZone",
                                          "Province", "Organization", "Disease", "Pest", "Pathogen", "QAPair",
                                          "DocumentChunk", "ProtectionEvidence")},
        "inference": _json(RESULTS / "reasoning" / "inference_summary.json"),
        "linkpred": _json(RESULTS / "linkpred" / "metrics.json"),
        "eval": _json(next(iter(sorted((RESULTS / "eval").glob("ollama*/summary.json"))), Path("-"))) if (RESULTS / "eval").exists() else None,
    }


app.mount("/static", StaticFiles(directory=STATIC), name="static")


def main():
    import uvicorn
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--host", default="127.0.0.1")
    a = ap.parse_args()
    print("Loading the knowledge graph (about 10-20 s) ...")
    s = qa().kg.stats()
    print(f"Ready: {s['explicit_triples']:,} explicit + {s['inferred_triples']:,} inferred triples, LLM = {qa().llm.name}")
    print(f"Open http://localhost:{a.port} in your browser.  Ctrl+C to stop.")
    uvicorn.run(app, host=a.host, port=a.port, log_level="warning")


if __name__ == "__main__":
    main()
