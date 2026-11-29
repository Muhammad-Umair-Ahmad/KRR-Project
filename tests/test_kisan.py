"""Regression tests.  Run:  pytest -q   (after `python -m kisan build`)"""
import json
import os
import re
from pathlib import Path

import pytest

os.environ.setdefault("KZ_LLM_BACKEND", "offline")
ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def qa():
    from kisan.qa.pipeline import KisanQA
    return KisanQA()


def test_upgrade_report_region_fix():
    rep = json.loads((ROOT / "results/build/upgrade_report.json").read_text())
    assert rep["regions"]["kp_records_after_fix"] > rep["regions"]["kp_records_before_fix_exact_label_only"]
    assert rep["zones_mapped"] == 17
    assert rep["protection"]["facts"] >= 60


def test_reasoner_has_no_violations():
    s = json.loads((ROOT / "results/reasoning/inference_summary.json").read_text())
    assert s["disjointness_violation_count"] == 0 and s["functional_violation_count"] == 0
    for rule in ("rdfs9-subclass", "rdfs7-subproperty", "owl-inverse", "owl-transitive", "owl-property-chain", "owl-sameas"):
        assert s["by_rule"].get(rule, 0) > 0, rule


def test_inference_dependent_queries():
    s = json.loads((ROOT / "results/sparql/query_summary.json").read_text())
    for q in ("05_inferred_has_variety", "06_inferred_cereal_crops", "08_inferred_mentions",
              "17_punjab_wheat_varieties_chain", "21_yellow_rust_pathogen_sameas"):
        assert s[q]["explicit"] == 0 and s[q]["inferred"] > 0, q


def test_linkpred_beats_baselines():
    m = json.loads((ROOT / "results/linkpred/metrics.json").read_text())["test_metrics_mean_std"]
    for rel in m:
        assert m[rel]["transe"]["MRR"]["mean"] > m[rel]["frequency"]["MRR"]["mean"] > m[rel]["random"]["MRR"]["mean"]


def test_validation():
    v = json.loads((ROOT / "results/validation/validation_summary.json").read_text())
    assert v["shacl_conforms"] and v.get("hermit_consistent", True)


def test_linker_variety_and_date(qa):
    links = qa.retriever.linker.link("Who bred cris467? Can I sow on 7th June?")
    assert any(qa.kg.label(v) == "CRIS 467" for v in links.entities["SeedVariety"])
    assert links.date == (6, 7, 159)


def test_grounded_multihop_with_inferred_chain(qa):
    a = qa.ask("Who bred the cotton variety CRIS-467 and which disease is it reported to be resistant to?")
    kinds = {e["kind"] for e in a.evidence}
    text = " ".join(e["statement"] for e in a.evidence)
    assert "inferred" in kinds and "Sakrand" in text and "leaf curl" in text


def test_insufficient_evidence_does_not_invent(qa):
    a = qa.ask("Which fungicide should I spray on rice for bacterial blight and at what dose?")
    assert not a.sufficient and "not contain enough evidence" in a.answer
    assert not re.search(r"\d+\s*(ml|g|gm)\b", a.answer)


def test_predictions_are_labelled(qa):
    a = qa.ask("In which province is potato variety Cerata listed?")
    preds = [e for e in a.evidence if e["kind"] == "predicted"]
    assert preds and all("PREDICTION" in e["statement"] for e in preds)


def test_no_api_keys_in_repo():
    pat = re.compile(r"(sk-[A-Za-z0-9]{20,}|gsk_[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{30,})")
    for p in list(ROOT.glob("config/*")) + list(ROOT.glob("src/**/*.py")) + list(ROOT.glob("*.md")):
        if p.is_file():
            assert not pat.search(p.read_text(errors="ignore")), p
