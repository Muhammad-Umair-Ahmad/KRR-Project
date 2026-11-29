"""Retrieve graph-inspection questions from the original CQ-to-SPARQL mapping.

All answers are generated from query rows at runtime. Archive metadata describes
lexical mentions only; no archived treatment answers become advisory evidence.
"""
import re
from collections import defaultdict

from kisan.common import KZ, RDF, RDFS, SPARQL_DIR
from kisan.qa.kg import Evidence


def retrieve_mapped(retriever, r) -> bool:
    q = r.question.lower()
    name = None
    if "also occur" in q and "calendar" in q and "workbook" in q and "wheat" in q:
        name = "02_calendar_variety_breeder"
    elif "each crop" in q and ("status" in q or "how many" in q):
        name = "04_variety_counts"
    elif "inverse" in q and "wheat" in q:
        name = "05_inferred_has_variety"
    elif "cereals" in q and ("inferred" in q or "explicitly typed" in q):
        name = "06_inferred_cereal_crops"
    elif ("co-occur" in q or "co occur" in q) and "wheat" in q and "archive" in q.replace("unvalidated", "archive"):
        name = "07_qa_disease_mentions"
    elif "general entity mentions" in q and "wheat" in q:
        name = "08_inferred_mentions"
    elif "variety-list sources" in q and "crops mentioned" in q:
        name = "09_qa_to_variety_sources"
    elif "records need review" in q and ("weather templates" in q or "encoding" in q):
        name = "10_qa_quality_flags"
    elif "pdf passages" in q and "wheat" in q:
        name = "11_pdf_provenance"
    elif "numeric agriculture indicators" in q:
        name = "12_report_observations"
    elif "calendar variety names" in q and "lack" in q:
        name = "13_unmatched_calendar_varieties"
    elif "records of each" in q and "source" in q:
        name = "14_source_coverage"
    elif "archived records" in q and "rust" in q and "status" in q:
        name = "15_wheat_yellow_rust_evidence"
    if name is None:
        return False
    text = (SPARQL_DIR / "queries" / f"{name}.rq").read_text()
    if name in {"08_inferred_mentions", "10_qa_quality_flags", "15_wheat_yellow_rust_evidence"}:
        # Long literals live in the separate text index, not structured.nt.
        text = text.replace("SELECT ?qa ?question", "SELECT ?qa").replace("?qa ?question", "?qa")
        text = re.sub(r";\s*kz:question\s+\?question", "", text)
    elif name == "11_pdf_provenance":
        text = text.replace("?chunk ?text", "?chunk").replace("kz:text ?text ; ", "")
    rows = list(retriever.kg.g.query(text))
    r.queries.append({"template": name, "sparql": text})
    r.intents.append("graph_inspection")
    if name == "02_calendar_variety_breeder":
        grouped = defaultdict(list)
        for row in rows:
            grouped[(str(row.varietyName), str(row.breeder))].append(row)
        for (variety, breeder), records in sorted(grouped.items()):
            zones = ", ".join(sorted({str(x.zoneName) for x in records}))
            r.evidence.append(Evidence(
                statement=f"Wheat variety {variety} is named by the calendar in {zones}; its variety-workbook breeder is {breeder}.",
                kind="explicit", source="Crop calendar and variety workbook", locator=f"sparql/queries/{name}.rq"))
        return True
    if name in {"04_variety_counts", "05_inferred_has_variety"}:
        for start in range(0, len(rows), 8):
            chunk = rows[start:start + 8]
            if name == "04_variety_counts":
                facts = [f"{x.cropName} ({x.status}): {x.varietyCount}" for x in chunk]
                statement = "Distinct variety counts by crop and source status: " + "; ".join(facts) + "."
                kind, triples = "explicit", []
            else:
                statement = "Wheat hasVariety links inferred from inverse varietyOf: " + ", ".join(str(x.name) for x in chunk) + "."
                kind = "inferred"
                triples = [retriever.kg.triple(r.links.first("Crop"), KZ.hasVariety, x.variety) for x in chunk]
            r.evidence.append(Evidence(statement=statement, kind=kind, source="Project graph query",
                                      locator=f"sparql/queries/{name}.rq", triples=triples,
                                      rule="owl-inverse" if kind == "inferred" else ""))
        return True
    if name == "08_inferred_mentions" and rows:
        triples = [retriever.kg.triple(row.qa, KZ.mentionsEntity, r.links.first("Crop")) for row in rows]
        r.evidence.append(Evidence(
            statement=f"The query returns {len(rows)} archived Q&A examples with inferred Wheat mentionsEntity links, because mentionsCrop is a subproperty of mentionsEntity. These are lexical mentions, not verified agriculture advice; the query is limited to 25 examples.",
            kind="inferred", source="Project graph query", locator=f"sparql/queries/{name}.rq",
            triples=triples, rule="rdfs7-subproperty"))
        r.gaps.append("the mention query displays at most 25 examples, not every archived wheat mention")
        return True
    for row in rows:
        values = {str(k): v for k, v in row.asdict().items()}
        if name == "11_pdf_provenance":
            passage = next((t for t in retriever.kg.text_rows if t["iri"] == str(values["chunk"])), None)
            if passage:
                values["text"] = passage["text"]
        # Include source text for passages, but archive questions and answers are
        # excluded: only mention metadata is appropriate for these CQs.
        if name == "08_inferred_mentions":
            statement = f"Archived Q&A record {values['qa']} has an inferred general entity mention of Wheat (lexical mention, not a verified agriculture claim)."
            triples = [(values["qa"], KZ.mentionsEntity, r.links.first("Crop"))] if r.links.first("Crop") else []
        else:
            parts = []
            for key, value in values.items():
                if key in {"question", "chunk", "window", "variety", "crop"}:
                    continue
                label = re.sub(r"(?<!^)(?=[A-Z])", " ", key)
                v = str(value)[:200] if key == "text" else retriever.kg.label(value)
                parts.append(f"{label}: {v}")
            statement = "; ".join(parts) + "."
            triples = []
            if name == "05_inferred_has_variety" and r.links.first("Crop"):
                triples = [(r.links.first("Crop"), KZ.hasVariety, values["variety"])]
            elif name == "06_inferred_cereal_crops":
                triples = [(values["crop"], RDF.type, KZ.Crop), (values["crop"], RDF.type, KZ.CerealCrop)]
        if name == "07_qa_disease_mentions":
            statement += " Counts describe unvalidated lexical co-mentions, not confirmed crop-disease relationships."
            triples = []
            wheat = r.links.first("Crop")
            for disease in retriever.kg.g.subjects(RDFS.label, values["diseaseName"]):
                for qa in retriever.kg.g.subjects(KZ.mentionsDisease, disease):
                    if wheat and (qa, KZ.mentionsCrop, wheat) in retriever.kg.g:
                        triples += [(qa, KZ.mentionsDisease, disease), (qa, KZ.mentionsCrop, wheat)]
            r.evidence.append(retriever._ev(statement, triples, "Project graph query", f"sparql/queries/{name}.rq"))
            continue
        kind = "inferred" if name in {"05_inferred_has_variety", "06_inferred_cereal_crops", "08_inferred_mentions"} else "explicit"
        if name == "11_pdf_provenance":
            kind = "source-text"
        r.evidence.append(Evidence(statement=statement, kind=kind, source="Project graph query",
                                   locator=f"sparql/queries/{name}.rq", triples=[retriever.kg.triple(*t) for t in triples],
                                   rule={"05_inferred_has_variety": "owl-inverse", "06_inferred_cereal_crops": "rdfs9-subclass",
                                         "08_inferred_mentions": "rdfs7-subproperty"}.get(name, "")))
    if not rows:
        r.gaps.append("the mapped graph query returned no rows")
    elif name == "11_pdf_provenance" and len(rows) == 30:
        r.gaps.append("the passage query displays at most 30 source excerpts; inspect the source pages for full context")
    return True
