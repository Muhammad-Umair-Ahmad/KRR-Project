"""Explainable forward chaining for the schema constructs used by this ontology.

This is an intentionally bounded RDFS/OWL rule subset, not a complete OWL DL
reasoner. GraphDB's owl2-rl ruleset supplies the independent server-side check.
"""
from rdflib import BNode, URIRef
from rdflib.namespace import OWL, RDF, RDFS
from .common import KZ, ROOT, fixed, graph, load_graph, write_json


def closure(explicit):
    """Apply subclass, subproperty, domain, range, inverse and transitive rules."""
    g = graph()
    g += explicit
    evidence = {}
    rules = []
    for s, p, o in g:
        if p in (RDFS.subClassOf, RDFS.subPropertyOf, RDFS.domain, RDFS.range, OWL.inverseOf):
            # OWL existential restrictions are not class-to-class subclass rules.
            if isinstance(o, URIRef):
                rules.append((s, p, o))
    transitive = list(g.subjects(RDF.type, OWL.TransitiveProperty))
    priority = {RDFS.subClassOf: 0, RDFS.subPropertyOf: 1, OWL.inverseOf: 2, RDFS.domain: 3, RDFS.range: 4}
    rules.sort(key=lambda t: (priority[t[1]], tuple(map(str,t))))
    while True:
        additions = {}
        for a, pred, b in rules:
            schema = (a, pred, b)
            if pred == RDFS.subClassOf:
                for entity in list(g.subjects(RDF.type, a)):
                    additions.setdefault((entity, RDF.type, b), ('rdfs9 subclass', [(entity, RDF.type, a), schema]))
            elif pred == RDFS.subPropertyOf:
                for s, o in list(g.subject_objects(a)):
                    additions.setdefault((s, b, o), ('rdfs7 subproperty', [(s, a, o), schema]))
            elif pred in (RDFS.domain, RDFS.range):
                for s, o in list(g.subject_objects(a)):
                    node = s if pred == RDFS.domain else o
                    # RDF literal datatype membership must not be emitted with a
                    # literal subject: ordinary RDF permits only IRIs/blank nodes.
                    if not isinstance(node, (URIRef, BNode)):
                        continue
                    additions.setdefault((node, RDF.type, b), ('rdfs2 domain' if pred == RDFS.domain else 'rdfs3 range', [(s, a, o), schema]))
            elif pred == OWL.inverseOf:
                for s, o in list(g.subject_objects(a)):
                    additions.setdefault((o, b, s), ('owl inverse', [(s, a, o), schema]))
                for s, o in list(g.subject_objects(b)):
                    additions.setdefault((o, a, s), ('owl inverse', [(s, b, o), schema]))
        for prop in transitive:
            for a, b in list(g.subject_objects(prop)):
                for c in list(g.objects(b, prop)):
                    additions[(a, prop, c)] = ('owl transitive', [(a, prop, b), (b, prop, c), (prop, RDF.type, OWL.TransitiveProperty)])
        new = {t: e for t, e in additions.items() if t not in g}
        if not new:
            break
        for t, proof in new.items():
            g.add(t)
            evidence[t] = proof
    return g, evidence


def run():
    explicit = load_graph()
    print(f'Reasoning over {len(explicit):,} explicit schema and instance triples...', flush=True)
    inferred_graph, proofs = closure(explicit)
    delta = graph()
    for t in proofs:
        delta.add(t)
    delta.serialize(ROOT / 'RDF_Knowledge_Graph/inferred.ttl', format='turtle')
    # Persist materialized union for optional offline query tools; explicit files stay unchanged.
    # Three different constructs, each conclusion absent before reasoning.
    examples = []
    for kind, predicate in [('subclass', RDF.type), ('subproperty', KZ.mentionsEntity), ('inverse', KZ.hasVariety)]:
        candidates = []
        for triple, (rule, premises) in proofs.items():
            if triple[1] != predicate:
                continue
            if kind == 'subclass' and (triple[2] != KZ.Crop or 'subclass' not in rule):
                continue
            if kind == 'subproperty' and 'subproperty' not in rule:
                continue
            if kind == 'inverse' and 'inverse' not in rule:
                continue
            if all(p in explicit for p in premises):
                candidates.append((triple, rule, premises))
        if not candidates:
            raise AssertionError(f'No explicit-premise inference for {kind}')
        triple, rule, premises = sorted(candidates, key=lambda x: tuple(map(str, x[0])))[0]
        examples.append({'construct': kind, 'rule': rule,
                         'explicit_facts_and_schema': [[str(n) for n in p] for p in premises],
                         'inferred_fact': [str(n) for n in triple],
                         'absent_from_explicit_graph': triple not in explicit,
                         'present_after_reasoning': triple in inferred_graph})
    write_json(ROOT / 'Results/inference_examples.json', examples)
    write_json(ROOT / 'Results/reasoning_summary.json', {
        'engine': 'Kisan documented RDFS/OWL forward-chaining subset',
        'supported_rules': ['subClassOf instance propagation', 'subPropertyOf', 'domain', 'range', 'inverseOf', 'TransitiveProperty'],
        'not_implemented': ['complete OWL DL reasoning', 'existential witness generation', 'all OWL2-RL rules', 'diagnosis or treatment rules'],
        'explicit_schema_and_instance_triples': len(explicit), 'inferred_triples': len(delta),
        'materialized_union_triples': len(inferred_graph),
        'rules_used': dict(__import__('collections').Counter(p[0] for p in proofs.values())),
    })
    print(f'Inferred {len(delta):,} new triples; 3 explicit-premise examples saved.', flush=True)


if __name__ == '__main__':
    run()
