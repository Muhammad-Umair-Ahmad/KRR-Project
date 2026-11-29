"""Upgrade the Iteration 1 A-Box (v1.0) to v1.1.

Input : rdf/iteration1/instances_v1_0.ttl.gz  (built in Iteration 1 from data/raw/)
        data/curated/*.csv                     (Iteration 2 corrections and additions)
Output: rdf/instances.ttl        full explicit graph (import into GraphDB with the ontology)
        rdf/structured.nt        same graph without long text literals (used by reasoner + app)
        rdf/text_index.jsonl     Q&A and PDF passages for keyword retrieval
        results/build/upgrade_report.json

Fixes applied (see docs/ontology_changes.md):
  1 region strings -> canonical provinces (+ sector flag, raw text kept)
  2 zones locatedIn provinces; provinces inCountry Pakistan
  4 crop category classes from workbook sheets
  - singular/plural pest terms merged
  - crop-protection facts with ProtectionEvidence records
"""
from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict

from rdflib import BNode, Literal, URIRef
from rdflib.namespace import XSD

from kisan.common import (DATA_CURATED, INSTANCES, INSTANCES_V10, KZ, OWL, PROV, RDF, RDFS, RES, RESULTS,
                          SKOS, STRUCTURED, TEXT_INDEX, bind, load_graph, mint, slug)

YEARBOOK_SOURCE = RES["source/3eab9cb4d101"]
TEXT_PREDICATES = {KZ[p] for p in (
    "question", "answer", "rawQuestion", "rawAnswer", "text", "rawJSON", "commentsEN", "commentsES",
    "commentsFR", "commentsZH", "zoneDescription", "zonePractices")}


def read_csv(name: str) -> list[dict]:
    with open(DATA_CURATED / name, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def label(g, node) -> str:
    v = g.value(node, RDFS.label)
    return str(v) if v is not None else ""


class Upgrader:
    def __init__(self) -> None:
        print("loading Iteration 1 graph ...")
        self.g = load_graph(INSTANCES_V10)
        self.report: dict = {"input_triples": len(self.g)}
        self.country = next(self.g.subjects(RDF.type, KZ.Country))
        self.crops = {}
        for t in (KZ.Crop, KZ.CerealCrop):
            for c in self.g.subjects(RDF.type, t):
                self.crops[label(self.g, c).lower()] = c

    # ---------------------------------------------------------------- provinces and zones
    def provinces(self) -> None:
        g = self.g
        self.prov = {}
        for row in read_csv("provinces.csv"):
            p = RES[f"province/{row['slug']}"]
            self.prov[row["slug"]] = p
            g.add((p, RDF.type, KZ.Province))
            g.add((p, RDFS.label, Literal(row["label"])))
            for alt in filter(None, row["alt_labels"].split(";")):
                g.add((p, SKOS.altLabel, Literal(alt)))
            g.add((p, KZ.inCountry, self.country))
        zones = {label(g, z): z for z in g.subjects(RDF.type, KZ.AgroEcologicalZone)}
        mapped = 0
        for row in read_csv("zone_province.csv"):
            z = zones[row["zone_label"]]
            targets = [self.prov[s] for s in filter(None, row["provinces"].split(";"))]
            if targets:
                g.remove((z, KZ.inCountry, None))       # now inferred via locatedIn transitivity
                for p in targets:
                    g.add((z, KZ.locatedIn, p))
            else:
                g.add((z, KZ.locatedIn, self.country))
            g.add((z, KZ.mappingBasis, Literal(row["basis"])))
            mapped += 1
        assert mapped == len(zones), "every zone must be mapped"
        self.report["zones_mapped"] = mapped

    # ---------------------------------------------------------------- regions
    def regions(self) -> None:
        g = self.g
        mapping = {r["raw_label"]: r for r in read_csv("region_mapping.csv")}
        old_nodes, resolution = set(), Counter()
        before = Counter()
        for rec in list(g.subjects(RDF.type, KZ.VarietyRecord)):
            for loc in list(g.objects(rec, KZ.listedForRegion)):
                raw = label(g, loc)
                before[raw] += 1
                m = mapping.get(raw)
                if m is None:
                    raise KeyError(f"region '{raw}' missing from region_mapping.csv")
                g.remove((rec, KZ.listedForRegion, loc))
                old_nodes.add(loc)
                g.add((rec, KZ.listedForRegionRaw, Literal(raw)))
                g.add((rec, KZ.regionResolution, Literal(m["resolution"])))
                resolution[m["resolution"]] += 1
                if m["sector"]:
                    g.add((rec, KZ.listingSector, Literal(m["sector"])))
                for s in filter(None, m["provinces"].split(";")):
                    g.add((rec, KZ.listedForRegion, self.prov[s]))
        removed = 0
        for loc in old_nodes:
            if not any(True for _ in g.subject_predicates(loc)):
                for t in list(g.triples((loc, None, None))):
                    g.remove(t)
                    removed += 1
        kp = self.prov["khyber-pakhtunkhwa"]
        self.report["regions"] = {
            "raw_region_values": len(before),
            "old_location_nodes_removed": len(old_nodes),
            "triples_removed_with_old_nodes": removed,
            "resolution_counts": dict(resolution),
            "kp_records_before_fix_exact_label_only": before.get("Khyber Pakhtunkhwa", 0),
            "kp_records_after_fix": len(set(g.subjects(KZ.listedForRegion, kp))),
            "records_per_province": {label(g, p): len(set(g.subjects(KZ.listedForRegion, p)))
                                     for p in self.prov.values()},
        }

    # ---------------------------------------------------------------- crop categories
    def categories(self) -> None:
        g = self.g
        sheet_cat = {r["sheet_name"]: r["category"] for r in read_csv("sheet_category.csv")}
        cats = defaultdict(set)
        for rec in g.subjects(RDF.type, KZ.VarietyRecord):
            crop = g.value(rec, KZ.forCrop)
            sheet = str(g.value(rec, KZ.sheetName))
            if sheet in sheet_cat:
                cats[crop].add(sheet_cat[sheet])
        for r in read_csv("crop_category_overrides.csv"):
            cats[self.crops[r["crop_label"].lower()]].add(r["category"])
        counts = Counter()
        for crop in set(self.crops.values()):
            for c in cats.get(crop, ()):
                g.add((crop, RDF.type, KZ[c]))
                counts[c] += 1
            if cats.get(crop):
                g.remove((crop, RDF.type, KZ.Crop))     # kz:Crop is now inferred by rdfs9
        self.report["crop_categories"] = dict(counts)
        self.report["uncategorised_crops"] = sorted(label(g, c) for c in set(self.crops.values()) if not cats.get(c))

    # ---------------------------------------------------------------- term merges
    def merges(self) -> None:
        g = self.g
        merged = []
        for r in read_csv("term_merges.csv"):
            cls = KZ[r["kind"]]
            by_label = {label(g, n).lower(): n for n in g.subjects(RDF.type, cls)}
            var, can = by_label.get(r["variant_label"]), by_label.get(r["canonical_label"])
            if var is None or can is None:
                continue
            for s, p in list(g.subject_predicates(var)):
                g.remove((s, p, var))
                g.add((s, p, can))
            for t in list(g.triples((var, None, None))):
                g.remove(t)
            g.add((can, SKOS.altLabel, Literal(r["variant_label"])))
            merged.append(f"{r['variant_label']} -> {r['canonical_label']}")
        self.report["term_merges"] = merged

    # ---------------------------------------------------------------- crop protection
    def _entity(self, name: str, kind: str) -> URIRef:
        g = self.g
        if kind == "Crop":
            return self.crops[name.lower()]
        if kind.startswith("SeedVariety:"):
            crop = self.crops[kind.split(":", 1)[1].lower()]
            for v in g.subjects(KZ.varietyOf, crop):
                if label(g, v).lower() == name.lower():
                    return v
            raise KeyError(f"variety {name} not found")
        cls = KZ[kind]
        for n in g.subjects(RDF.type, cls):
            names = {label(g, n).lower()} | {str(a).lower() for a in g.objects(n, SKOS.altLabel)}
            if name.lower() in names:
                return n
        n = mint(kind.lower(), kind, name)
        g.add((n, RDF.type, cls))
        g.add((n, RDFS.label, Literal(name)))
        if kind == "Pathogen":
            g.add((n, KZ.scientificName, Literal(name)))
        self.new_entities[kind] += 1
        return n

    def protection(self) -> None:
        g = self.g
        self.new_entities = Counter()
        sources = {"yearbook": YEARBOOK_SOURCE}
        for r in read_csv("external_sources.csv"):
            s = RES[f"source/{r['key']}"]
            sources[r["key"]] = s
            g.add((s, RDF.type, KZ.SourceDocument))
            g.add((s, RDFS.label, Literal(r["label"])))
            g.add((s, KZ.sourceURL, Literal(r["url"], datatype=XSD.anyURI)))
            g.add((s, KZ.sourceNote, Literal(f"{r['citation']} {r['licence_note']}")))
        pages = {}
        for p in g.subjects(KZ.pageOf, YEARBOOK_SOURCE):
            pages[int(g.value(p, KZ.pageNumber))] = p
        per_status, per_pred = Counter(), Counter()
        for r in read_csv("crop_protection_facts.csv"):
            s = self._entity(r["subject"], r["subject_type"])
            o = self._entity(r["object"], r["object_type"])
            pred = OWL.sameAs if r["predicate"] == "sameAs" else KZ[r["predicate"]]
            g.add((s, pred, o))
            ev = RES[f"protection-evidence/{r['fact_id'].lower()}"]
            g.add((ev, RDF.type, KZ.ProtectionEvidence))
            g.add((ev, KZ.evidenceSubject, s))
            g.add((ev, KZ.evidenceProperty, pred))
            g.add((ev, KZ.evidenceObject, o))
            g.add((ev, KZ.recordOf, sources[r["source"]]))
            g.add((ev, PROV.wasDerivedFrom, sources[r["source"]]))
            g.add((ev, KZ.sourceLocator, Literal(r["locator"])))
            g.add((ev, KZ.excerpt, Literal(r["excerpt"])))
            g.add((ev, KZ.evidenceStatus, Literal(r["evidence_status"])))
            if r["source"] == "yearbook":
                g.add((ev, KZ.evidencePage, pages[int(r["locator"])]))
            per_status[r["evidence_status"]] += 1
            per_pred[r["predicate"]] += 1
        self.report["protection"] = {"facts": sum(per_status.values()), "by_status": dict(per_status),
                                     "by_predicate": dict(per_pred), "new_entities": dict(self.new_entities)}

    # ---------------------------------------------------------------- outputs
    def write(self) -> None:
        g = bind(self.g)
        self.report["output_triples"] = len(g)
        print("writing", INSTANCES.relative_to(INSTANCES.parents[1]), "...")
        g.serialize(INSTANCES, format="turtle")
        structured = bind(type(g)())
        rows = []
        for s, p, o in g:
            if p in TEXT_PREDICATES or p == KZ.rawJSON:
                continue
            if (s, RDF.type, KZ.SpreadsheetRow) in g:
                continue
            structured.add((s, p, o))
        structured.serialize(STRUCTURED, format="nt", encoding="utf-8")
        self.report["structured_triples"] = len(structured)
        for qa in g.subjects(RDF.type, KZ.QAPair):
            rows.append({"iri": str(qa), "kind": "qa", "text": f"Q: {g.value(qa, KZ.question)}\nA: {g.value(qa, KZ.answer)}",
                         "status": str(g.value(qa, KZ.evidenceStatus)), "flags": str(g.value(qa, KZ.qualityFlags) or ""),
                         "source": label(g, g.value(qa, KZ.recordOf)), "locator": f"row {g.value(qa, KZ.sourceRow)}"})
        for ch in g.subjects(RDF.type, KZ.DocumentChunk):
            page = g.value(ch, KZ.chunkOf)
            rows.append({"iri": str(ch), "kind": "pdf", "text": str(g.value(ch, KZ.text)),
                         "status": str(g.value(ch, KZ.evidenceStatus)), "flags": "",
                         "source": label(g, g.value(ch, KZ.recordOf)), "locator": f"page {g.value(page, KZ.pageNumber)}"})
        with open(TEXT_INDEX, "w", encoding="utf-8") as fh:
            for r in rows:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        self.report["text_index_rows"] = len(rows)
        out = RESULTS / "build"
        out.mkdir(parents=True, exist_ok=True)
        (out / "upgrade_report.json").write_text(json.dumps(self.report, indent=2, ensure_ascii=False))
        print(json.dumps(self.report, indent=2, ensure_ascii=False))


def upgrade() -> None:
    u = Upgrader()
    u.provinces()
    u.regions()
    u.categories()
    u.merges()
    u.protection()
    from kisan.build.advisory import enrich
    u.report["advisory"] = enrich(u.g)
    u.write()


if __name__ == "__main__":
    upgrade()
