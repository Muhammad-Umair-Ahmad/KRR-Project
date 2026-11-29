"""Validate ontology + knowledge graph v1.1.

1. SHACL (pyshacl, RDFS inference) on the explicit graph with the ontology.
2. OWL 2 DL check + HermiT consistency on ontology + entity-level data (owlready2, needs Java).
   The same file (ontology/kisan_zindabad_with_data.owl) is the one to open in Protégé.
3. Disjointness / functional-property checks come from the symbolic reasoner summary.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import time

from kisan.common import (INSTANCES, KZ, ONTOLOGY_DIR, ONTOLOGY_TTL, RDF, RESULTS, SHAPES_TTL, STRUCTURED,
                          bind, load_graph)

WITH_DATA = ONTOLOGY_DIR / "kisan_zindabad_with_data.owl"
SKIP_TYPES = {KZ.QAPair, KZ.DocumentChunk, KZ.DocumentPage, KZ.SpreadsheetRow}


def shacl() -> dict:
    from pyshacl import validate
    data = load_graph(INSTANCES)
    onto = load_graph(ONTOLOGY_TTL)
    shapes = load_graph(SHAPES_TTL)
    t0 = time.time()
    conforms, report_graph, report_text = validate(data, shacl_graph=shapes, ont_graph=onto, inference="rdfs",
                                                   allow_warnings=True)
    out = RESULTS / "validation"
    out.mkdir(parents=True, exist_ok=True)
    (out / "shacl_report.txt").write_text(report_text)
    return {"shacl_conforms": bool(conforms), "shacl_seconds": round(time.time() - t0, 1)}


def write_with_data() -> int:
    """Ontology + entity-level individuals (crops, varieties, zones, records ...) without text records."""
    data = load_graph(STRUCTURED)
    skip = {s for t in SKIP_TYPES for s in data.subjects(RDF.type, t)}
    g = bind(load_graph(ONTOLOGY_TTL))
    from rdflib.namespace import OWL
    for s, p, o in data:
        if s in skip or o in skip:
            continue
        g.add((s, p, o))
        if p == RDF.type:
            g.add((s, RDF.type, OWL.NamedIndividual))   # OWLAPI/owlready2 need explicit individuals
    g.serialize(WITH_DATA, format="xml")
    return len(g)


def hermit() -> dict:
    if shutil.which("java") is None:
        return {"hermit": "skipped (java not found)"}
    try:
        import owlready2
    except ImportError:
        return {"hermit": "skipped (pip install owlready2)"}
    world = owlready2.World()
    onto = world.get_ontology(WITH_DATA.as_uri()).load()
    t0 = time.time()
    try:
        with onto:
            owlready2.sync_reasoner_hermit(world, infer_property_values=False, debug=0)
        consistent = True
        unsat = [str(c) for c in world.inconsistent_classes()]
    except owlready2.OwlReadyInconsistentOntologyError:
        consistent, unsat = False, []
    return {"hermit_consistent": consistent, "hermit_unsatisfiable_classes": unsat,
            "hermit_seconds": round(time.time() - t0, 1),
            "individuals": len(list(onto.individuals())), "classes": len(list(onto.classes()))}


def owl_dl_profile() -> dict:
    """Quick structural checks that matter for OWL 2 DL (functional properties must be simple)."""
    from rdflib.namespace import OWL, RDFS
    onto = load_graph(ONTOLOGY_TTL)
    non_simple = set(onto.subjects(RDF.type, OWL.TransitiveProperty)) | set(onto.subjects(OWL.propertyChainAxiom, None))
    changed = True
    while changed:                       # super-properties of non-simple properties are non-simple
        changed = False
        for p, q in onto.subject_objects(RDFS.subPropertyOf):
            if p in non_simple and q not in non_simple:
                non_simple.add(q)
                changed = True
    bad = [str(p) for p in onto.subjects(RDF.type, OWL.FunctionalProperty) if p in non_simple]
    return {"functional_properties_are_simple": not bad, "non_simple_functional": bad}


def main() -> None:
    res = {'validation_scope': 'SHACL on full explicit instances; HermiT on entity-level export excluding text records.',
           'owl_profile_check_scope': 'Partial structural check for non-simple functional properties; not a complete OWL 2 DL profile checker.',
           'functional_check_scope': 'Multiple distinct RDF values flagged for review; object-property multiplicity alone is not an OWL inconsistency under no unique-name assumption.'}
    res.update(owl_dl_profile())
    res["with_data_triples"] = write_with_data()
    res.update(hermit())
    res.update(shacl())
    summ = RESULTS / "reasoning" / "inference_summary.json"
    if summ.exists():
        s = json.loads(summ.read_text())
        res["disjointness_violations"] = s["disjointness_violation_count"]
        res["functional_violations"] = s["functional_violation_count"]
    out = RESULTS / "validation"
    out.mkdir(parents=True, exist_ok=True)
    (out / "validation_summary.json").write_text(json.dumps(res, indent=2))
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
