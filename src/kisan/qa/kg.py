"""Knowledge-graph store used by the QA application.

Loads the explicit graph (structured.nt + ontology) and the materialised inferences (inferred.nq),
and remembers for every triple whether it is EXPLICIT or INFERRED (and by which rule).
Link predictions are kept apart (results/linkpred/completion_predictions.csv) and labelled PREDICTED.
"""
from __future__ import annotations

import csv
import json
import re
import time
from dataclasses import dataclass, field
from functools import lru_cache

from rdflib import Dataset, Literal, URIRef

from kisan.common import (INFERRED, KZ, ONTOLOGY_TTL, RDFS, RESULTS, SKOS, STRUCTURED, TEXT_INDEX, bind,
                          load_graph)
from kisan.reasoning.symbolic import RULE_GRAPH, RULE_TEXT


@dataclass
class Evidence:
    """One numbered piece of evidence shown to the user and passed to the LLM."""
    statement: str
    kind: str                     # explicit | inferred | predicted | source-text | unvalidated-text
    source: str = ""
    locator: str = ""
    triples: list = field(default_factory=list)   # [(s, p, o, kind, rule)]
    rule: str = ""
    score: float | None = None
    id: str = ""

    def to_dict(self):
        return {"id": self.id, "statement": self.statement, "kind": self.kind, "source": self.source,
                "locator": self.locator, "rule": self.rule, "score": self.score,
                "triples": [[str(a) for a in t] for t in self.triples]}


class KG:
    def __init__(self) -> None:
        t0 = time.time()
        self.g = load_graph(STRUCTURED, ONTOLOGY_TTL)
        self.n_explicit = len(self.g)
        self.rule_of: dict[tuple, str] = {}
        ds = Dataset()
        ds.parse(INFERRED, format="nquads")
        for s, p, o, ctx in ds.quads():
            t = (s, p, o)
            if t not in self.g:
                self.rule_of[t] = str(ctx).replace(RULE_GRAPH, "")
        for t in self.rule_of:
            self.g.add(t)
        bind(self.g)
        self.load_seconds = round(time.time() - t0, 1)
        self._labels: dict = {}
        self.text_rows = [json.loads(l) for l in open(TEXT_INDEX, encoding="utf-8")]
        self.predictions = self._load_predictions()

    # ------------------------------------------------------------------ helpers
    def label(self, node) -> str:
        if isinstance(node, Literal):
            return str(node)
        if node not in self._labels:
            v = self.g.value(node, RDFS.label)
            self._labels[node] = str(v) if v is not None else str(node).rsplit("/", 1)[-1]
        return self._labels[node]

    def kind(self, s, p, o) -> tuple[str, str]:
        t = (URIRef(s) if not isinstance(s, (URIRef, Literal)) else s, p, o)
        if t in self.rule_of:
            return "inferred", self.rule_of[t]
        return "explicit", ""

    def triple(self, s, p, o):
        k, rule = self.kind(s, p, o)
        return (s, p, o, k, rule)

    def query(self, q: str, **bindings):
        """Run a SPARQL SELECT with VALUES-free initBindings."""
        return list(self.g.query(q, initBindings=bindings or None))

    def _load_predictions(self) -> list[dict]:
        p = RESULTS / "linkpred" / "completion_predictions.csv"
        if not p.exists():
            return []
        with open(p, encoding="utf-8") as fh:
            return list(csv.DictReader(fh))

    def stats(self) -> dict:
        return {"explicit_triples": self.n_explicit, "inferred_triples": len(self.rule_of),
                "text_passages": len(self.text_rows), "load_seconds": self.load_seconds}


@lru_cache(maxsize=1)
def get_kg() -> KG:
    return KG()


def rule_text(rule: str) -> str:
    return RULE_TEXT.get(rule, rule)


def norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(text).lower()).strip()


def compact(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(text).lower())


__all__ = ["KG", "Evidence", "get_kg", "norm", "compact", "rule_text", "KZ", "SKOS", "RDFS"]
