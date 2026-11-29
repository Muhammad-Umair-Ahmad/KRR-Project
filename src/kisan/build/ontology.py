"""Build ontology v1.2 from the archived ontology and documented additions.

Output: ontology/kisan_zindabad.ttl (Turtle) and ontology/kisan_zindabad.owl (RDF/XML for Protégé).
"""
from __future__ import annotations

import re

from rdflib import Literal

from kisan.common import (KZ, ONTOLOGY_ADDITIONS, ONTOLOGY_OWL, ONTOLOGY_TTL, ONTOLOGY_V10, OWL, RDF,
                          RDFS, bind, load_graph)

# One-line definitions for the v1.0 terms (v1.0 only had labels).
DEFINITIONS = {
    "AgriculturalEntity": "Agricultural thing a farmer asks about: crop, variety, disease, pest, symptom, pathogen.",
    "Crop": "A crop species or crop type, e.g. wheat, cotton, mango.",
    "CerealCrop": "Cereal grain crop, e.g. wheat, rice, maize.",
    "SeedVariety": "A named, crop-scoped seed variety or cultivar, e.g. wheat variety Akbar-2019.",
    "Disease": "A plant disease term, e.g. yellow rust.",
    "Pest": "An insect, mite or other pest term, e.g. whitefly.",
    "Symptom": "A visible symptom term, e.g. yellow stripes.",
    "Location": "A geographic place.",
    "Country": "A country.",
    "AgroEcologicalZone": "An agro-ecological zone used by the crop calendar, e.g. Central Punjab.",
    "Organization": "A breeding institute, university or company.",
    "SourceDocument": "One supplied source file (spreadsheet, CSV or PDF) with its hash and provenance note.",
    "SourceRecord": "A record extracted from a source document; every record keeps its source locator.",
    "CalendarRecord": "A row of the crop calendar.",
    "PlantingWindow": "A crop-calendar sowing window binding a crop, a zone and a date interval.",
    "VarietyRecord": "One listing row of the registered/released variety workbook.",
    "QAPair": "An unvalidated agriculture question-answer record from the merged Q&A corpus.",
    "DocumentPage": "The extracted text of one physical PDF page.",
    "DocumentChunk": "A searchable overlapping passage of a PDF page.",
    "SpreadsheetRow": "A non-empty worksheet row kept as cell-addressed JSON.",
    "NumericObservation": "A numeric indicator manually transcribed from a report page.",
    "forCrop": "The crop a record is about.",
    "inZone": "The agro-ecological zone of a calendar record.",
    "listsVariety": "A seed variety named in a calendar record.",
    "describesVariety": "The seed variety a variety-list record describes.",
    "bredBy": "Breeding organisation named in a variety-list record.",
    "varietyOf": "The crop of a seed variety.",
    "hasVariety": "Inverse of varietyOf (never asserted; always inferred).",
    "locatedIn": "Transitive geographic containment.",
    "inCountry": "Country of a location (sub-property of locatedIn).",
    "recordOf": "Source document a record comes from.",
    "pageOf": "Source document of a PDF page (sub-property of recordOf).",
    "chunkOf": "Page a PDF passage belongs to.",
    "rawRow": "Original spreadsheet row of a record.",
    "mentionsEntity": "A record's text mentions an agricultural entity (lexical match, not a diagnosis).",
    "mentionsCrop": "A record's text mentions a crop.",
    "mentionsDisease": "A record's text mentions a disease term.",
    "mentionsPest": "A record's text mentions a pest term.",
    "mentionsSymptom": "A record's text mentions a symptom term.",
    "observationLocation": "Location an observation refers to.",
    "evidenceStatus": "Evidence status of a record or fact, e.g. unvalidated-qa, source-listed-variety.",
}

UNUSED = ["commentsRU", "commentsAR"]  # declared in v1.0 but never used by any instance


def humanise(name: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", " ", name).lower()


def build() -> None:
    g = load_graph(ONTOLOGY_V10)
    # remove v1.0 version info (replaced by additions)
    g.remove((KZ[""], OWL.versionInfo, None))
    for name in UNUSED:
        g.remove((KZ[name], None, None))
    # readable property labels: "bredBy" -> "bred by"@en
    for p in set(g.subjects(RDF.type, OWL.ObjectProperty)) | set(g.subjects(RDF.type, OWL.DatatypeProperty)):
        if str(p).startswith(str(KZ)):
            local = str(p)[len(str(KZ)):]
            g.remove((p, RDFS.label, None))
            g.add((p, RDFS.label, Literal(humanise(local), lang="en")))
    for local, text in DEFINITIONS.items():
        g.set((KZ[local], RDFS.comment, Literal(text, lang="en")))
    g += load_graph(ONTOLOGY_ADDITIONS)
    g += load_graph(ONTOLOGY_TTL.parent / "advisory_v1_2.ttl")
    g += load_graph(ONTOLOGY_TTL.parent / "diagnostics_v1_3.ttl")
    g.set((KZ[""], OWL.versionInfo, Literal("1.3.0")))
    bind(g)
    g.serialize(ONTOLOGY_TTL, format="turtle")
    g.serialize(ONTOLOGY_OWL, format="xml")
    classes = len(set(g.subjects(RDF.type, OWL.Class)) - {None})
    ops = len(set(g.subjects(RDF.type, OWL.ObjectProperty)))
    dps = len(set(g.subjects(RDF.type, OWL.DatatypeProperty)))
    print(f"ontology v1.3 written: {len(g)} triples, {classes} classes, {ops} object properties, "
          f"{dps} datatype properties -> {ONTOLOGY_TTL.name}, {ONTOLOGY_OWL.name}")


if __name__ == "__main__":
    build()
