"""Proof traces must cite actual RDF premises, including schema list nodes."""
from rdflib import BNode, Graph, Namespace
from rdflib.collection import Collection
from rdflib.namespace import RDF, RDFS, OWL

from kisan.reasoning.symbolic import Reasoner


def test_predicate_provenance_is_annotation_metadata_not_an_owl_individual():
    from kisan.common import KZ, ONTOLOGY_TTL, load_graph
    from rdflib import URIRef
    onto = load_graph(ONTOLOGY_TTL)
    assert (KZ.evidenceProperty, RDF.type, OWL.AnnotationProperty) in onto
    assert (KZ.evidenceProperty, RDF.type, OWL.ObjectProperty) not in onto
    assert not list(onto.objects(KZ.evidenceProperty, RDFS.domain))
    assert (URIRef('http://purl.org/dc/terms/modified'), RDF.type, OWL.AnnotationProperty) in onto


def test_proofs_use_real_subclass_inverse_and_chain_axioms():
    n = Namespace("urn:proof-test:")
    onto, data = Graph(), Graph()
    onto.add((n.A, RDFS.subClassOf, n.B))
    onto.add((n.B, RDFS.subClassOf, n.C))
    onto.add((n.p, OWL.inverseOf, n.q))
    head = BNode()
    Collection(onto, head, [n.p, n.r])
    onto.add((n.shortcut, OWL.propertyChainAxiom, head))
    data.add((n.x, RDF.type, n.A))
    data.add((n.y, n.q, n.x))
    data.add((n.y, n.r, n.z))
    reasoner = Reasoner(data + onto, onto)
    reasoner.run()
    for fact in [(n.x, RDF.type, n.C), (n.x, n.p, n.y), (n.x, n.shortcut, n.z)]:
        assert fact in reasoner.inferred
        premises = reasoner.premises(fact)
        assert premises and all(t in reasoner.facts for t in premises)
