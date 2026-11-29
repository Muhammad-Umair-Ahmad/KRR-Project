"""Import the current explicit graph into a dedicated GraphDB repository.

Adapted from the recovered Iteration 1 importer. Inferred.nq is never imported.
Existing nonempty repositories require --replace and a matching project title.
"""
from __future__ import annotations

import argparse
import csv
import json
import hashlib
import sys
from pathlib import Path

import requests
from rdflib import Graph

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from kisan.common import INSTANCES, ONTOLOGY_TTL, RESULTS, SPARQL_DIR


def run(base="http://localhost:7200", repo="kisan-zindabad", replace=False, rdf_file=None):
    session = requests.Session()

    def call(method, path, **kwargs):
        r = session.request(method, base.rstrip("/") + path, timeout=600, **kwargs)
        if not r.ok:
            raise RuntimeError(f"GraphDB {method} {path}: HTTP {r.status_code}: {r.text[:2000]}")
        return r

    def query(text, inferred):
        return call("POST", f"/repositories/{repo}", data={"query": text, "infer": str(inferred).lower()},
                    headers={"Accept": "application/sparql-results+json"}).json()

    repos = call("GET", "/rest/repositories").json()
    if repo not in {r["id"] for r in repos}:
        config = (ROOT / "config/graphdb.ttl").read_text().replace('rep:repositoryID "kisan-zindabad"', f'rep:repositoryID "{repo}"')
        call("POST", "/rest/repositories", files={"config": ("config.ttl", config, "text/turtle")})
    else:
        title = call("GET", f"/rest/repositories/{repo}").json().get("title", "")
        n = int(query("SELECT (COUNT(*) AS ?n) WHERE { ?s ?p ?o }", False)["results"]["bindings"][0]["n"]["value"])
        if n and (not replace or "Kisan Zindabad" not in title):
            raise RuntimeError("Nonempty repository: use a new project repository, or --replace for an existing Kisan Zindabad repository.")
    explicit = Graph().parse(rdf_file, format='turtle') if rdf_file else Graph().parse(ONTOLOGY_TTL).parse(INSTANCES)
    call("PUT", f"/repositories/{repo}/statements", data=explicit.serialize(format="nt", encoding="utf-8"),
         headers={"Content-Type": "application/n-triples"})
    out = RESULTS / "graphdb"
    summary = {"endpoint": base, "repository": repo, "inferred_file_imported": False, "queries": {}}
    if rdf_file:
        source = Path(rdf_file)
        summary.update(input_file=str(source), input_sha256=hashlib.sha256(source.read_bytes()).hexdigest())
    for path in sorted((SPARQL_DIR / "queries").glob("*.rq")):
        counts = {}
        for mode, inferred in [("explicit", False), ("inferred", True)]:
            result = query(path.read_text(), inferred)
            folder = out / mode
            folder.mkdir(parents=True, exist_ok=True)
            (folder / f"{path.stem}.json").write_text(json.dumps(result, indent=2))
            cols, rows = result["head"]["vars"], result["results"]["bindings"]
            with (folder / f"{path.stem}.csv").open("w", newline="") as fh:
                writer = csv.writer(fh)
                writer.writerow(cols)
                writer.writerows([[r.get(c, {}).get("value", "") for c in cols] for r in rows])
            counts[mode] = len(rows)
        summary["queries"][path.stem] = counts
        print(path.stem, counts, flush=True)
    imported = int(query("SELECT (COUNT(*) AS ?n) WHERE { ?s ?p ?o }", False)["results"]["bindings"][0]["n"]["value"])
    summary.update(explicit_triples=imported, explicit_count_matches_source=imported == len(explicit))
    (out / "summary.json").write_text(json.dumps(summary, indent=2))
    if imported != len(explicit):
        raise AssertionError("GraphDB explicit import count does not match the source graph")
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base", default="http://localhost:7200")
    ap.add_argument("--repo", default="kisan-zindabad")
    ap.add_argument("--replace", action="store_true")
    ap.add_argument("--rdf", type=Path, help="Import a self-contained explicit Turtle export instead of the two source files")
    a = ap.parse_args()
    run(a.base, a.repo, a.replace, a.rdf)
