"""Shared paths, namespaces and small helpers."""
from __future__ import annotations

import gzip
import hashlib
import re
import unicodedata
from pathlib import Path

from rdflib import Graph, Namespace, URIRef
from rdflib.namespace import OWL, RDF, RDFS, SKOS, XSD

ROOT = Path(__file__).resolve().parents[2]
DATA_RAW = ROOT / "data" / "raw"
DATA_CURATED = ROOT / "data" / "curated"
ONTOLOGY_DIR = ROOT / "ontology"
RDF_DIR = ROOT / "rdf"
RESULTS = ROOT / "results"
SPARQL_DIR = ROOT / "sparql"

ONTOLOGY_V10 = ONTOLOGY_DIR / "archive" / "kisan_zindabad_v1_0.ttl"
ONTOLOGY_ADDITIONS = ONTOLOGY_DIR / "additions_v1_1.ttl"
ONTOLOGY_TTL = ONTOLOGY_DIR / "kisan_zindabad.ttl"
ONTOLOGY_OWL = ONTOLOGY_DIR / "kisan_zindabad.owl"
SHAPES_TTL = ONTOLOGY_DIR / "shapes.ttl"

INSTANCES_V10 = RDF_DIR / "iteration1" / "instances_v1_0.ttl.gz"
INSTANCES = RDF_DIR / "instances.ttl"            # full explicit A-Box v1.1 (load into GraphDB)
STRUCTURED = RDF_DIR / "structured.nt"           # explicit A-Box without long text literals (app/reasoner)
INFERRED = RDF_DIR / "inferred.nq"               # materialised inferences, one named graph per rule (never import as explicit data)
INFERENCE_LOG = RDF_DIR / "inference_provenance.json"
TEXT_INDEX = RDF_DIR / "text_index.jsonl"        # Q&A and PDF passages for keyword retrieval

KZ = Namespace("https://w3id.org/kisan-zindabad/ontology/")
RES = Namespace("https://w3id.org/kisan-zindabad/resource/")
PROV = Namespace("http://www.w3.org/ns/prov#")

__all__ = [
    "ROOT", "KZ", "RES", "PROV", "OWL", "RDF", "RDFS", "SKOS", "XSD", "Graph", "URIRef",
    "slug", "mint", "load_graph", "bind",
]


def slug(text: str) -> str:
    text = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode()
    text = re.sub(r"[^A-Za-z0-9]+", "-", text).strip("-").lower()
    return text or "x"


def mint(kind: str, *parts: str) -> URIRef:
    """Mint a resource IRI the same way as Iteration 1: kind / readable slug + 10-char SHA-256 suffix."""
    key = "|".join(str(p) for p in parts)
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()[:10]
    return RES[f"{kind}/{slug(parts[-1])}-{digest}"]


def bind(g: Graph) -> Graph:
    g.bind("kz", KZ)
    g.bind("res", RES)
    g.bind("prov", PROV)
    g.bind("skos", SKOS)
    g.bind("owl", OWL)
    return g


def load_graph(*paths: Path) -> Graph:
    g = bind(Graph())
    for p in paths:
        p = Path(p)
        fmt = "nt" if p.suffix == ".nt" or p.name.endswith(".nt.gz") else "turtle"
        if p.suffix == ".gz":
            with gzip.open(p, "rb") as fh:
                g.parse(data=fh.read(), format=fmt)
        else:
            g.parse(p, format=fmt)
    return g
