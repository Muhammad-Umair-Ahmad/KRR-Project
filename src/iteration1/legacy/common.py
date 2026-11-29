from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from pathlib import Path

from rdflib import Graph, Namespace, URIRef
from rdflib.namespace import DCTERMS, OWL, RDF, RDFS, SKOS, XSD

ROOT = Path(__file__).resolve().parents[1]
KZ = Namespace('https://w3id.org/kisan-zindabad/ontology/')
RES = Namespace('https://w3id.org/kisan-zindabad/resource/')
PROV = Namespace('http://www.w3.org/ns/prov#')


def graph():
    g = Graph()
    for prefix, uri in [('kz', KZ), ('res', RES), ('prov', PROV), ('dct', DCTERMS),
                        ('rdf', RDF), ('rdfs', RDFS), ('owl', OWL), ('xsd', XSD), ('skos', SKOS)]:
        g.bind(prefix, uri)
    return g


def clean(value):
    """Conservative whitespace/Unicode repair; original content is preserved separately."""
    if value is None:
        return ''
    s = unicodedata.normalize('NFKC', str(value))
    s = s.replace('Â\xa0', ' ').replace('\xa0', ' ').replace('\x00', '')
    return re.sub(r'\s+', ' ', s).strip()


def key(value):
    return re.sub(r'[^a-z0-9]', '', clean(value).casefold())


def uri(kind, value):
    text = clean(value)
    slug = re.sub(r'[^a-z0-9]+', '-', text.casefold()).strip('-')[:72] or 'record'
    return URIRef(RES[f'{kind}/{slug}-{hashlib.sha256(text.encode()).hexdigest()[:10]}'])


def fixed(kind, value):
    return URIRef(RES[f'{kind}/{value}'])


def write_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, default=str) + '\n')


def load_graph(inferred=False):
    g = graph()
    g.parse(ROOT / 'Ontology/kisan_zindabad.ttl')
    g.parse(ROOT / 'RDF_Knowledge_Graph/instances.ttl')
    if inferred:
        g.parse(ROOT / 'RDF_Knowledge_Graph/inferred.ttl')
    return g

