"""Run every query in sparql/queries/ twice: explicit graph only, and explicit + inferred graph.

The zero / non-zero contrast proves which answers depend on inference (same idea as switching
GraphDB's "include inferred" button). Results -> results/sparql/{explicit,inferred}/*.csv
"""
from __future__ import annotations

import csv
import json
import time

from rdflib import Dataset

from kisan.common import INFERRED, INSTANCES, ONTOLOGY_TTL, RESULTS, SPARQL_DIR, bind, load_graph


def load_inferred_into(g):
    ds = Dataset()
    ds.parse(INFERRED, format="nquads")
    for s, p, o, _ in ds.quads():
        g.add((s, p, o))
    return g


def run_all(only: str | None = None) -> dict:
    t0 = time.time()
    explicit = load_graph(INSTANCES, ONTOLOGY_TTL)
    full = bind(load_inferred_into(load_graph(INSTANCES, ONTOLOGY_TTL)))
    print(f"loaded explicit={len(explicit)} explicit+inferred={len(full)} in {time.time() - t0:.0f}s")
    summary = {}
    for q in sorted((SPARQL_DIR / "queries").glob("*.rq")):
        if only and only not in q.name:
            continue
        text = q.read_text()
        row = {}
        for mode, g in (("explicit", explicit), ("inferred", full)):
            res = g.query(text)
            out = RESULTS / "sparql" / mode
            out.mkdir(parents=True, exist_ok=True)
            rows = list(res)
            with open(out / f"{q.stem}.csv", "w", newline="", encoding="utf-8") as fh:
                w = csv.writer(fh, lineterminator="\n")
                w.writerow([str(v) for v in res.vars])
                for r in rows:
                    w.writerow(["" if v is None else str(v) for v in r])
            row[mode] = len(rows)
        row["inference_dependent"] = row["explicit"] == 0 and row["inferred"] > 0
        summary[q.stem] = row
        print(f"{q.stem:45s} explicit={row['explicit']:6d}  with-inference={row['inferred']:6d}"
              f"{'   <- needs inference' if row['inference_dependent'] else ''}")
    (RESULTS / "sparql" / "query_summary.json").write_text(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    import sys
    run_all(sys.argv[1] if len(sys.argv) > 1 else None)
