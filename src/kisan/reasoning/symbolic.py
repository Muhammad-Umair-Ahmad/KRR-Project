"""Forward-chaining symbolic reasoner with rule provenance.

Implements the OWL 2 RL / RDFS rules that the Kisan Zindabad ontology actually uses, so every inferred
triple can be explained (which rule, which premises). This is a project-specific subset, not a complete OWL 2 RL implementation; this local engine lets the application show the reasoning path.

Rules (W3C OWL 2 RL names):
  scm-sco/cax-sco  rdfs9   subclass                 x a C, C ⊑ D        ⟹ x a D
  prp-spo1         rdfs7   subproperty              x p y, p ⊑ q        ⟹ x q y
  prp-dom          rdfs2   domain                   x p y, dom(p)=C     ⟹ x a C
  prp-rng          rdfs3   range                    x p y, rng(p)=C     ⟹ y a C
  prp-inv1/2       inverse                          x p y, p ≡ q⁻       ⟹ y q x
  prp-trp          transitive                       x p y, y p z        ⟹ x p z
  prp-spo2         property chain                   x p1 y, y p2 z      ⟹ x q z
  eq-sym/eq-rep-*  owl:sameAs                       a ≡ b, x p a        ⟹ x p b
Checks (reported, not inferred): cax-dw (disjoint classes), prp-fp (functional properties).

Output: rdf/inferred.nq  (named graph per rule)   results/reasoning/inference_summary.json
"""
from __future__ import annotations

import json
import time
from collections import Counter, defaultdict

from rdflib import Dataset, Graph, Literal, URIRef
from rdflib.collection import Collection

from kisan.common import (INFERRED, KZ, ONTOLOGY_TTL, OWL, RDF, RDFS, RESULTS, STRUCTURED, load_graph)

RULE_GRAPH = "urn:kisan-zindabad:rule:"
# evidence-record links describe a source statement and are not copied across owl:sameAs
SAMEAS_SKIP = {OWL.sameAs, RDF.type, KZ.evidenceSubject, KZ.evidenceObject, KZ.evidenceProperty}
RULE_TEXT = {
    "rdfs9-subclass": "x rdf:type C and C rdfs:subClassOf D, therefore x rdf:type D",
    "rdfs7-subproperty": "x p y and p rdfs:subPropertyOf q, therefore x q y",
    "rdfs2-domain": "x p y and p rdfs:domain C, therefore x rdf:type C",
    "rdfs3-range": "x p y and p rdfs:range C, therefore y rdf:type C",
    "owl-inverse": "x p y and p owl:inverseOf q, therefore y q x",
    "owl-transitive": "x p y and y p z and p is transitive, therefore x p z",
    "owl-property-chain": "x p1 y and y p2 z and q owl:propertyChainAxiom (p1 p2), therefore x q z",
    "owl-sameas": "a owl:sameAs b and x p a, therefore x p b (and symmetric sameAs)",
}


class Schema:
    def __init__(self, onto: Graph):
        self.onto = onto
        self.sub = defaultdict(set)
        for c, d in onto.subject_objects(RDFS.subClassOf):
            if isinstance(c, URIRef) and isinstance(d, URIRef):
                self.sub[c].add(d)
        self.supers = {c: self._closure(c, self.sub) for c in list(self.sub)}
        self.subprop = defaultdict(set)
        for p, q in onto.subject_objects(RDFS.subPropertyOf):
            self.subprop[p].add(q)
        self.domain = {p: d for p, d in onto.subject_objects(RDFS.domain) if isinstance(d, URIRef)}
        self.range = {p: r for p, r in onto.subject_objects(RDFS.range)
                      if isinstance(r, URIRef) and str(r).startswith(str(KZ))}
        self.inverse = defaultdict(set)
        for p, q in onto.subject_objects(OWL.inverseOf):
            self.inverse[p].add(q)
            self.inverse[q].add(p)
        self.transitive = set(onto.subjects(RDF.type, OWL.TransitiveProperty))
        self.functional = set(onto.subjects(RDF.type, OWL.FunctionalProperty))
        self.chains = []
        for q, lst in onto.subject_objects(OWL.propertyChainAxiom):
            steps = list(Collection(onto, lst))
            if len(steps) == 2:
                self.chains.append((q, steps[0], steps[1]))
        self.disjoint = []
        for d in onto.subjects(RDF.type, OWL.AllDisjointClasses):
            self.disjoint.append(list(Collection(onto, onto.value(d, OWL.members))))

    @staticmethod
    def _closure(c, edges):
        seen, stack = set(), [c]
        while stack:
            for d in edges.get(stack.pop(), ()):
                if d not in seen:
                    seen.add(d)
                    stack.append(d)
        return seen

    @staticmethod
    def path(start, end, edges, predicate):
        """Recover actual schema edges rather than inventing a transitive shortcut."""
        stack = [(start, [])]
        seen = set()
        while stack:
            node, path = stack.pop()
            if node == end:
                return path
            if node in seen:
                continue
            seen.add(node)
            stack.extend((n, path + [(node, predicate, n)]) for n in edges.get(node, ()))
        return []


class Reasoner:
    def __init__(self, data: Graph, onto: Graph):
        self.schema = Schema(onto)
        self.explicit = set(data)
        self.facts = set(self.explicit)
        self.inferred: dict[tuple, str] = {}
        self.by_p = defaultdict(set)
        for s, p, o in self.facts:
            self.by_p[p].add((s, o))

    def _add(self, t, rule, new):
        if t not in self.facts and t not in new:
            new[t] = rule

    def run(self, max_rounds: int = 10) -> None:
        S = self.schema
        for rnd in range(max_rounds):
            new: dict[tuple, str] = {}
            for (x, c) in self.by_p[RDF.type]:
                for d in S.supers.get(c, ()):
                    self._add((x, RDF.type, d), "rdfs9-subclass", new)
            for p, pairs in list(self.by_p.items()):
                if p == RDF.type:
                    continue
                qs = Schema._closure(p, S.subprop)
                dom, rng, invs = S.domain.get(p), S.range.get(p), S.inverse.get(p, ())
                for (x, y) in pairs:
                    for q in qs:
                        self._add((x, q, y), "rdfs7-subproperty", new)
                    if dom is not None and str(p).startswith(str(KZ)):
                        self._add((x, RDF.type, dom), "rdfs2-domain", new)
                    if rng is not None and not isinstance(y, Literal):
                        self._add((y, RDF.type, rng), "rdfs3-range", new)
                    for q in invs:
                        if not isinstance(y, Literal):
                            self._add((y, q, x), "owl-inverse", new)
            for p in S.transitive:
                succ = defaultdict(set)
                for (x, y) in self.by_p[p]:
                    succ[x].add(y)
                for x, ys in succ.items():
                    for y in ys:
                        for z in succ.get(y, ()):
                            if z != x:
                                self._add((x, p, z), "owl-transitive", new)
            for q, p1, p2 in S.chains:
                succ2 = defaultdict(set)
                for (y, z) in self.by_p[p2]:
                    succ2[y].add(z)
                for (x, y) in self.by_p[p1]:
                    for z in succ2.get(y, ()):
                        self._add((x, q, z), "owl-property-chain", new)
            same = self.by_p[OWL.sameAs]
            for (a, b) in list(same):
                self._add((b, OWL.sameAs, a), "owl-sameas", new)
                for p, pairs in list(self.by_p.items()):
                    if p in SAMEAS_SKIP or not str(p).startswith(str(KZ)):
                        continue
                    for (x, y) in pairs:
                        if y == a:                       # eq-rep-o
                            self._add((x, p, b), "owl-sameas", new)
                        if x == a:                       # eq-rep-s
                            self._add((b, p, y), "owl-sameas", new)
            if not new:
                self.rounds = rnd + 1
                return
            for t, rule in new.items():
                self.facts.add(t)
                self.inferred[t] = rule
                self.by_p[t[1]].add((t[0], t[2]))
        self.rounds = max_rounds
        raise RuntimeError("Reasoning did not reach a fixed point within max_rounds; no complete materialization was written.")

    # ------------------------------------------------------------------ checks
    def check(self) -> dict:
        types = defaultdict(set)
        for (x, c) in self.by_p[RDF.type]:
            types[x].add(c)
        dw = []
        for members in self.schema.disjoint:
            ms = set(members)
            for x, cs in types.items():
                hit = cs & ms
                if len(hit) > 1:
                    dw.append({"individual": str(x), "classes": sorted(map(str, hit))})
        fp = []
        for p in self.schema.functional:
            vals = defaultdict(set)
            for (x, y) in self.by_p[p]:
                vals[x].add(y)
            for x, ys in vals.items():
                if len(ys) > 1:
                    fp.append({"subject": str(x), "property": str(p), "values": sorted(map(str, ys))})
        return {"disjointness_violations": dw[:20], "disjointness_violation_count": len(dw),
                "functional_violations": fp[:20], "functional_violation_count": len(fp)}

    # ------------------------------------------------------------------ explanation
    def premises(self, t: tuple) -> list[tuple]:
        """Return one set of supporting triples for an inferred triple (for explainability)."""
        s, p, o = t
        rule = self.inferred.get(t)
        S = self.schema
        F = self.facts
        if rule is None:
            return []
        if rule == "rdfs9-subclass":
            for c in (c for (x, c) in self.by_p[RDF.type] if x == s):
                if o in S.supers.get(c, ()) and (s, RDF.type, c) in F and c != o:
                    return [(s, RDF.type, c)] + Schema.path(c, o, S.sub, RDFS.subClassOf)
        if rule == "rdfs7-subproperty":
            for q in [q for q, sups in S.subprop.items() if p in Schema._closure(q, S.subprop)]:
                if (s, q, o) in F:
                    return [(s, q, o)] + Schema.path(q, p, S.subprop, RDFS.subPropertyOf)
        if rule == "owl-inverse":
            for q in S.inverse.get(p, ()):
                if (o, q, s) in F:
                    axiom = (q, OWL.inverseOf, p) if (q, OWL.inverseOf, p) in S.onto else (p, OWL.inverseOf, q)
                    return [(o, q, s), axiom]
        if rule == "owl-transitive":
            for (x, y) in self.by_p[p]:
                if x == s and (y, p, o) in F:
                    return [(s, p, y), (y, p, o), (p, RDF.type, OWL.TransitiveProperty)]
        if rule == "owl-property-chain":
            for q, p1, p2 in S.chains:
                if q == p:
                    for (x, y) in self.by_p[p1]:
                        if x == s and (y, p2, o) in F:
                            head = next(h for h in S.onto.objects(q, OWL.propertyChainAxiom)
                                        if list(Collection(S.onto, h)) == [p1, p2])
                            axioms = [(q, OWL.propertyChainAxiom, head)]
                            node = head
                            while node != RDF.nil:
                                first, rest = S.onto.value(node, RDF.first), S.onto.value(node, RDF.rest)
                                axioms += [(node, RDF.first, first), (node, RDF.rest, rest)]
                                node = rest
                            return [(s, p1, y), (y, p2, o), *axioms]
        if rule == "owl-sameas":
            for (a, b) in self.by_p[OWL.sameAs]:
                if b == o and (s, p, a) in F:
                    return [(s, p, a), (a, OWL.sameAs, b)]
                if b == s and (a, p, o) in F:
                    return [(a, p, o), (a, OWL.sameAs, b)]
                if p == OWL.sameAs and (s, o) == (b, a):
                    return [(a, OWL.sameAs, b)]
        if rule == "rdfs2-domain":
            for q, d in S.domain.items():
                if d == o:
                    for (x, y) in self.by_p[q]:
                        if x == s:
                            return [(s, q, y), (q, RDFS.domain, o)]
        if rule == "rdfs3-range":
            for q, r in S.range.items():
                if r == o:
                    for (x, y) in self.by_p[q]:
                        if y == s:
                            return [(x, q, s), (q, RDFS.range, o)]
        return []


def load_reasoner() -> Reasoner:
    data = load_graph(STRUCTURED)
    onto = load_graph(ONTOLOGY_TTL)
    r = Reasoner(data + onto, onto)   # schema triples are part of the explicit graph
    r.run()
    return r


def materialise() -> None:
    t0 = time.time()
    r = load_reasoner()
    cg = Dataset()
    for t, rule in r.inferred.items():
        cg.graph(URIRef(RULE_GRAPH + rule)).add(t)
    cg.serialize(INFERRED, format="nquads", encoding="utf-8")
    by_rule = Counter(r.inferred.values())
    by_pred = Counter(str(p) for (_, p, _) in r.inferred)
    summary = {"explicit_triples": len(r.explicit), "inferred_triples": len(r.inferred), "rounds": r.rounds,
               "by_rule": dict(by_rule), "top_inferred_predicates": dict(by_pred.most_common(15)),
               "rules": RULE_TEXT, **r.check(), "seconds": round(time.time() - t0, 1)}
    out = RESULTS / "reasoning"
    out.mkdir(parents=True, exist_ok=True)
    (out / "inference_summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps({k: v for k, v in summary.items() if k != "rules"}, indent=2))


if __name__ == "__main__":
    materialise()
