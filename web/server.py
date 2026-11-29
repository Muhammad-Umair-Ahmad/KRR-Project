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
import subprocess
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fastapi import FastAPI, HTTPException, UploadFile, File                      # noqa: E402
from fastapi.responses import FileResponse, Response             # noqa: E402
from fastapi.staticfiles import StaticFiles                      # noqa: E402
from pydantic import BaseModel, Field, model_validator             # noqa: E402
from rdflib.namespace import RDF, RDFS                           # noqa: E402

from kisan.common import KZ, RESULTS                             # noqa: E402
from kisan.qa.linker import MONTHS                               # noqa: E402
from kisan.qa.pipeline import KisanQA                            # noqa: E402
from kisan.advisory.service import AdvisoryService                # noqa: E402

STATIC = Path(__file__).resolve().parent / "static"
FRONTEND = Path(__file__).resolve().parent / "dist"
app = FastAPI(title="Kisan Zindabad", docs_url="/api/docs")
_lock = threading.RLock()          # serialise shared graph access, including lazy initialisation
_qa: KisanQA | None = None
_advisor: AdvisoryService | None = None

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


def advisor():
    global _advisor
    with _lock:
        if _advisor is None:
            _advisor = AdvisoryService(qa())
        return _advisor


class AskIn(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    mode: str = "grounded"          # grounded | llm_only
    session_id: str | None = Field(default=None, max_length=80)
    context: dict | None = None
    generate_explanation: bool = False


class SessionIn(BaseModel):
    context: dict = Field(default_factory=dict)


class ContextIn(SessionIn):
    session_id: str = Field(min_length=20, max_length=80)


@app.post('/api/session')
def create_session(body: SessionIn):
    try:
        with _lock:return advisor().create(body.context)
    except ValueError as exc:raise HTTPException(422, str(exc))


@app.post('/api/context')
def update_context(body: ContextIn):
    try:
        with _lock:return advisor().update(body.session_id,body.context)
    except KeyError:raise HTTPException(404,'Session not found; start a new farm session.')
    except ValueError as exc:raise HTTPException(422,str(exc))


@app.get('/api/session/{session_id}/history')
def session_history(session_id: str):
    try:
        with _lock:
            ctx,_=advisor().store.get(session_id)
            return {'context':ctx.to_dict(),'turns':advisor().store.history(session_id),'image':advisor().store.image(session_id),'cases':advisor().store.cases(session_id)}
    except KeyError:raise HTTPException(404,'Session not found.')


@app.delete('/api/session/{session_id}')
def delete_session(session_id: str):
    try:
        with _lock:advisor().store.delete(session_id)
    except KeyError:raise HTTPException(404,'Session not found.')
    return {'deleted':True}


@app.get('/api/session/{session_id}/trace/{turn_id}')
def decision_trace(session_id: str,turn_id: int):
    try:
        with _lock:turns=advisor().store.history(session_id,100)
    except KeyError:raise HTTPException(404,'Session not found.')
    turn=next((t for t in turns if t['turn_id']==turn_id),None)
    if turn is None:raise HTTPException(404,'Decision not found in this session.')
    return Response(turn['result']['trace_ttl'],media_type='text/turtle',
                    headers={'Content-Disposition':f'attachment; filename="decision-{turn_id}.ttl"'})


class SowIn(BaseModel):
    month: int = Field(ge=1, le=12)
    day: int = Field(ge=1, le=31)
    province: str | None = None
    crop: str | None = None

    @model_validator(mode="after")
    def valid_date(self):
        from kisan.qa.linker import MONTH_LEN
        if self.day > MONTH_LEN[self.month - 1]:
            raise ValueError("day is invalid for this month")
        return self


def _json(path: Path):
    return json.loads(path.read_text()) if path.exists() else None


@app.get("/")
def index():
    return FileResponse(FRONTEND / "index.html" if (FRONTEND / "index.html").exists() else STATIC / "index.html", headers={"Cache-Control":"no-store"})


@app.get('/chat')
def chat_page():
    """Directly load or refresh the separate React assistant page."""
    return index()


@app.get('/explorer')
def explorer():
    """Original research tools, including comparison, planner and graph inspection."""
    return FileResponse(STATIC / 'index.html')


@app.get('/favicon.svg')
def favicon():
    return FileResponse(ROOT / 'web/frontend/public/favicon.svg', media_type='image/svg+xml')


@app.get("/api/health")
def health():
    q = qa()
    return {"ok": True, "llm": q.llm.name, "llm_status": q.llm.status(), **q.kg.stats()}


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
    from datetime import datetime
    from zoneinfo import ZoneInfo
    q = qa()
    return {"provinces": provinces, "crops": crops_with_windows,
            "core_provinces":['Punjab','Sindh'],"core_crops":['Wheat','Rice','Cotton'],
            "zones": [{"name":q.kg.label(z),'provinces':[q.kg.label(p) for p in q.kg.g.objects(z,KZ.locatedIn)
                        if (p,RDF.type,KZ.Province) in q.kg.g]} for z in sorted(q.kg.g.subjects(RDF.type,KZ.AgroEcologicalZone),key=q.kg.label)],
            "health_crops":["Wheat","Rice","Cotton","Tomato","Potato"],
            "languages":["en","ur-Latn","ur"],
            "image_assistance":__import__("kisan.advisory.images",fromlist=["availability"]).availability(),
            "today":datetime.now(ZoneInfo('Asia/Karachi')).date().isoformat()}


@app.get('/api/session/{sid}/cases')
def list_cases(sid: str):
    try:
        with _lock:return {'cases':advisor().store.cases(sid)}
    except KeyError:raise HTTPException(404,'Session not found.')


class CaseIn(BaseModel):
    case_id: str | None = None


@app.post('/api/session/{sid}/cases')
def select_case(sid: str, body: CaseIn):
    try:
        with _lock:
            context=advisor().store.select_case(sid,body.case_id)
            return {'context':context.to_dict(),'image':advisor().store.image(sid)}
    except KeyError:raise HTTPException(404,'Case not found in this session.')


@app.post('/api/session/{sid}/image')
async def inspect_image(sid: str, file: UploadFile = File(...)):
    from kisan.advisory.images import predict, MAX_BYTES
    try:
        with _lock:context,_=advisor().store.get(sid)
        content=await file.read(MAX_BYTES+1)
        from starlette.concurrency import run_in_threadpool
        prediction=await run_in_threadpool(predict,content,context.crop)
        with _lock:
            current,_=advisor().store.get(sid)
            if current.case_id!=context.case_id:raise HTTPException(409,'The crop case changed. Please attach the photo again.')
            advisor().store.image(sid,prediction)
        return prediction
    except KeyError:raise HTTPException(404,'Session not found; start a new farm session.')
    except ValueError as exc:raise HTTPException(422,str(exc))
    except RuntimeError:raise HTTPException(503,'The photo model could not run. Reinstall the pinned weights or continue with text investigation.')
    except (ImportError,FileNotFoundError):raise HTTPException(503,'Photo model unavailable. Run python scripts/fetch_crop_model.py and install the image extra. Text investigations remain available.')
    finally:await file.close()


@app.delete('/api/session/{sid}/image')
def clear_image(sid: str):
    try:
        with _lock:advisor().store.image(sid,clear=True)
        return {'cleared':True}
    except KeyError:raise HTTPException(404,'Session not found.')


@app.post("/api/ask")
def ask(body: AskIn):
    if not body.question.strip():
        raise HTTPException(400, "Please type a question.")
    if body.mode not in ("grounded", "llm_only"):
        raise HTTPException(400, "mode must be grounded or llm_only")
    with _lock:
        try:
            if body.session_id and body.mode=='grounded':
                return advisor().ask(body.session_id,body.question.strip(),body.context,body.generate_explanation)
            return qa().ask(body.question.strip(), body.mode).to_dict()
        except KeyError:
            raise HTTPException(404,'Session not found; start a new farm session.')
        except ValueError as e:
            raise HTTPException(422,str(e))
        except Exception as e:                       # LLM not running, timeout ...
            raise HTTPException(502, f"{type(e).__name__}: {e}. Is Ollama running? (see config/config.yaml)")


@app.post("/api/sowing")
def sowing(body: SowIn):
    """Planner: crop-calendar windows that cover a date (retrieval only, no LLM call)."""
    with _lock:
        opts = options()
    if body.province and body.province not in opts["provinces"]:
        raise HTTPException(400, "Choose a province from the planner options.")
    if body.crop and body.crop not in opts["crops"]:
        raise HTTPException(400, "Choose a crop from the planner options.")
    month = list(MONTHS)[body.month - 1].title()
    q = f"Which crops can be sown on {body.day} {month}"
    if body.crop:
        q = f"When can {body.crop} be sown on {body.day} {month}"
    if body.province:
        q += f" in {body.province}"
    else:
        q += " in Pakistan"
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
                                          "DocumentChunk", "SourceDocument", "AbioticDisorder", "ProtectionEvidence", "AdvisoryClaim", "TreatmentAuthorization")},
        "inference": _json(RESULTS / "reasoning" / "inference_summary.json"),
        "linkpred": _json(RESULTS / "linkpred" / "metrics.json"),
        "eval": _json(max((RESULTS / "eval").rglob("summary.json"), key=lambda p: p.stat().st_mtime, default=Path("-"))),
        "validation": _json(RESULTS / "validation" / "validation_summary.json"),
        "diagnostic_evaluation": (_json(RESULTS / "crop_diagnostics" / "results.json") or {}).get("summary"),
        "journey_evaluation": (_json(RESULTS / "farmer_journeys" / "results.json") or {}).get("summary"),
    }


app.mount("/static", StaticFiles(directory=STATIC), name="static")
app.mount('/assets', StaticFiles(directory=FRONTEND / 'assets', check_dir=False), name='frontend-assets')


def main():
    import uvicorn
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--host", default="127.0.0.1")
    a = ap.parse_args()
    from kisan.frontend_build import ensure_frontend
    try:ensure_frontend()
    except (RuntimeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f'Website startup stopped: {exc}') from exc
    print("Loading the knowledge graph (about 10-20 s) ...")
    s = qa().kg.stats()
    print(f"Ready: {s['explicit_triples']:,} explicit + {s['inferred_triples']:,} inferred triples, LLM = {qa().llm.name}")
    print(f"Open http://localhost:{a.port} in your browser.  Ctrl+C to stop.")
    uvicorn.run(app, host=a.host, port=a.port, log_level="warning")


if __name__ == "__main__":
    main()
