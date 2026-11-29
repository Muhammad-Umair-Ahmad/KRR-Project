"""Farmer-facing regressions for location, date, evidence and API failures."""
import importlib.util
from datetime import date
from pathlib import Path

import pytest


@pytest.fixture(scope="module")
def qa():
    # No network or LLM is required for the retrieval and API contract checks.
    from kisan.qa.pipeline import KisanQA
    q = KisanQA()
    q.llm.backend = "offline"
    q.llm.name = "offline-template"
    return q


@pytest.mark.parametrize("question", [
    "Which crops can be sown on 7 June in Punjab?",
    "Which crops can be sown on 2026-06-07 in Punjab?",
])
def test_equivalent_dates(qa, question):
    r = qa.retriever.retrieve(question)
    assert len(r.evidence) == 3
    assert {e.statement.split(' in ')[0] for e in r.evidence} == {
        "Sowing window for Cotton", "Sowing window for Guar", "Sowing window for Rice"}


def test_relative_date_and_invalid_date(qa):
    linker = qa.retriever.linker
    assert linker.link("sow today", today=date(2026, 11, 29)).date == (11, 29, 334)
    assert linker.link("sow tomorrow", today=date(2026, 12, 31)).date == (1, 1, 1)
    a = qa.ask("What can I sow in Punjab on 31 February?")
    assert not a.sufficient and a.coverage == "needs_clarification"


def test_month_includes_last_days(qa):
    r = qa.retriever.retrieve("What can I sow in Punjab in May?")
    assert any("Cotton" in e.statement and "30 May" in e.statement for e in r.evidence)


@pytest.mark.parametrize("q", [
    "What should I grow here and now?", "What can I sow in Lahore on June 7?",
    "What can I sow in Gilgit-Baltistan on June 7?",
    "Can I sow wheat in Punjab in July?",
    "Which wheat varieties can be sown on June 7 in Punjab?",
])
def test_no_nationwide_or_pdf_fallback(qa, q):
    a = qa.ask(q)
    assert not a.sufficient and a.gaps
    assert not any(e["kind"] == "source-text" for e in a.evidence)


def test_district_uses_source_zone_with_limitation(qa):
    a = qa.ask("What can I sow in Faisalabad on June 7?")
    assert a.sufficient and a.coverage == "partial"
    assert len(a.evidence) == 1 and "Rice" in a.evidence[0]["statement"]
    assert "zone-level" in " ".join(a.gaps)


@pytest.mark.parametrize("q, expected", [
    ("What seed rate should I use for wheat in Central Punjab?", "120 kg/ha"),
    ("How long does wheat take to grow in Central Punjab?", "140 - 160 days"),
    ("When should I harvest wheat in Central Punjab?", "15 March to 30 April"),
])
def test_calendar_details_and_supporting_triples(qa, q, expected):
    a = qa.ask(q)
    assert len(a.evidence) == 1 and expected in a.answer
    from rdflib import URIRef
    for e in qa.retriever.retrieve(q).evidence:
        assert all((s, p, o) in qa.kg.g for s, p, o, *_ in e.triples)
    assert a.cited == ["E1"]


def test_specific_zone_not_broadened_to_province(qa):
    r = qa.retriever.retrieve("Which wheat varieties are recommended in Central Punjab in Punjab?")
    assert r.evidence and all("for zone Central Punjab" in e.statement for e in r.evidence)


def test_sindh_province_not_only_same_named_zone(qa):
    r = qa.retriever.retrieve("Which cotton varieties are listed for Sindh?")
    assert "56 distinct" in r.evidence[0].statement


@pytest.mark.parametrize("q", [
    "How much fertilizer should I apply to wheat?", "How much water does wheat need?",
    "What is the weather in Lahore?", "What is the market price of wheat?",
    "What should I grow after wheat?",
    "Which registered fungicide should I spray on wheat for yellow rust and at what dose?",
])
def test_missing_sources_are_not_replaced_by_report_passages(qa, q):
    a = qa.ask(q)
    assert not a.sufficient and a.gaps and a.model.startswith("none")


def test_resistance_gap_and_crop_scope(qa):
    a = qa.ask("Which variety of wheat resists yellow rust?")
    assert a.coverage == "partial" and any("resistance claim" in g for g in a.gaps)
    assert not any("Cotton" in e["statement"] for e in a.evidence)


@pytest.fixture(scope="module")
def client(qa):
    from fastapi.testclient import TestClient
    path = Path(__file__).resolve().parents[1] / "web/server.py"
    spec = importlib.util.spec_from_file_location("kisan_web_test", path)
    server = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(server)
    server._qa = qa
    with TestClient(server.app) as c:
        yield c


def test_website_endpoints(client):
    home = client.get("/")
    assert home.status_code == 200
    assert home.headers["cache-control"] == "no-store"
    assert client.get("/chat").headers["cache-control"] == "no-store"
    assert client.get("/static/app.js").status_code == 200
    assert client.get("/api/health").json()["llm_status"]["ready"]
    assert "Punjab" in client.get("/api/options").json()["provinces"]
    assert client.get("/api/graph").json()["classes"]["Crop"] == 99
    a = client.post("/api/ask", json={"question": "Who bred CRIS-467?"})
    assert a.status_code == 200 and a.json()["evidence"]
    p = client.post("/api/sowing", json={"month": 6, "day": 7, "province": "Punjab"})
    assert p.status_code == 200 and len(p.json()["evidence"]) == 3


@pytest.mark.parametrize("body", [{"month": 0, "day": 7}, {"month": 13, "day": 7},
                                       {"month": 2, "day": 30}, {"month": 6, "day": 0}])
def test_planner_rejects_invalid_dates(client, body):
    assert client.post("/api/sowing", json=body).status_code == 422


def test_planner_rejects_unknown_filters(client):
    assert client.post("/api/sowing", json={"month": 6, "day": 7, "province": "Mars"}).status_code == 400
    assert client.post("/api/ask", json={"question": "  "}).status_code == 400


def test_missing_citations_have_visible_fallback(qa, monkeypatch):
    monkeypatch.setattr(qa.llm, "backend", "ollama")
    monkeypatch.setattr(qa.llm, "chat", lambda *args: "A claim without evidence citations.")
    a = qa.ask("What seed rate should I use for wheat in Central Punjab?")
    assert a.generation_note and a.model.startswith("evidence-template") and a.cited == ["E1"]
    assert a.raw_llm_answer == "A claim without evidence citations."


@pytest.mark.parametrize("index", range(15))
def test_original_competency_questions_retrieve_graph_evidence(qa, index):
    import json
    path = Path(__file__).resolve().parents[1] / "docs/iteration1/competency_questions.json"
    q = json.loads(path.read_text())[index]
    r = qa.retriever.retrieve(q["question"])
    assert r.sufficient and r.evidence, (q["id"], r.gaps)


def test_structured_grounding_keeps_model_claim_and_evidence_ids(qa, monkeypatch):
    monkeypatch.setattr(qa.llm, "backend", "ollama")
    monkeypatch.setattr(qa.llm, "chat", lambda *args: '{"claims":[{"text":"The calendar lists 120 kg/ha.","evidence_ids":["E1"]}],"limitations":[]}')
    a = qa.ask("What seed rate should I use for wheat in Central Punjab?")
    assert a.answer == "The calendar lists 120 kg/ha. [E1]"
    assert a.cited == ["E1"] and not a.generation_note


def test_malformed_structured_answer_is_not_displayed_as_grounded_json(qa, monkeypatch):
    monkeypatch.setattr(qa.llm, "backend", "ollama")
    replies = iter(['{"claims": "invalid [E1]"}', 'No evidence citations in this retry.'])
    monkeypatch.setattr(qa.llm, "chat", lambda *args: next(replies))
    a = qa.ask("What seed rate should I use for wheat in Central Punjab?")
    assert a.generation_note and a.answer.startswith("[offline template answer]")
    assert '"claims"' not in a.answer
