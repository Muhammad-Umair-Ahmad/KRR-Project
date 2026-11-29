"""Ingest scoped claims without promoting historical statements into global facts."""
from __future__ import annotations

import json
from rdflib import Literal
from kisan.common import DATA_CURATED, KZ, PROV, RDF, RDFS, RES, XSD, SKOS, mint, slug


def enrich(g):
    content = json.loads((DATA_CURATED / "advisory_claims.json").read_text())
    sources = {}
    for item in content["sources"]:
        s = RES[f"advisory-source/{item['id']}"]
        sources[item["id"]] = s
        g.add((s, RDF.type, KZ.SourceDocument))
        for p, v in [(RDFS.label, item['title']), (KZ.sourceURL, item['url']),
                     (KZ.sourceEdition, item.get('edition', 'undated')), (KZ.sourceNote, item['scope_note'])]:
            g.add((s, p, Literal(v, datatype=XSD.anyURI if p == KZ.sourceURL else None)))
    def entity(label, cls, crop=None):
        def key(s):return ''.join(c for c in s.lower() if c.isalnum())
        matches = [n for n in g.subjects(RDF.type, KZ[cls])
                   if any(key(str(o)) == key(label) for o in g.objects(n, RDFS.label))
                   and (crop is None or g.value(n, KZ.varietyOf) == crop)]
        if matches:return sorted(matches, key=str)[0]
        n = mint(cls.lower(), label, str(crop or ''), label)
        g.add((n, RDF.type, KZ[cls]));g.add((n, RDFS.label, Literal(label)))
        if crop:g.add((n, KZ.varietyOf, crop))
        return n
    # Crop category types may replace explicit kz:Crop until reasoning runs.
    def crop_entity(name):
        return next(n for n in g.subjects(RDFS.label, Literal(name)) if '/crop/' in str(n))
    for row in content['claims']:
        n = RES[f"advisory-claim/{row['id']}"]
        crop = crop_entity(row['crop'])
        g.add((n, RDF.type, KZ.AdvisoryClaim));g.add((n, KZ.claimCrop, crop))
        src = sources[row['source']]
        g.add((n, KZ.recordOf, src));g.add((n, PROV.wasDerivedFrom, src))
        for key, p in [('type', KZ.claimType), ('text', KZ.claimText), ('key', KZ.claimKey),
                       ('locator', KZ.sourceLocator), ('irrigation', KZ.irrigationRequirement),
                       ('part', KZ.plantPart), ('stage', KZ.claimGrowthStage), ('strength', KZ.traitStrength),
                       ('unit', KZ.measurementUnit), ('base', KZ.measurementBase)]:
            if row.get(key):g.add((n, p, Literal(row[key])))
        for key, p, default in [('polarity', KZ.claimPolarity, 'supports'), ('scope', KZ.claimScope, 'Pakistan'),
                                ('review', KZ.reviewStatus, 'source-checked')]:
            g.add((n, p, Literal(row.get(key, default))))
        g.add((n, KZ.checkedOn, Literal(content['checked_on']+'T00:00:00', datatype=XSD.dateTime)))
        g.add((n, KZ.excerpt, Literal('Paraphrase: ' + row['text'])))
        g.add((n,KZ.diagnosticWeight,Literal(row.get('weight',1),datatype=XSD.decimal)))
        if row.get('value') is not None:g.add((n, KZ.measurementValue, Literal(str(row['value']), datatype=XSD.decimal)))
        if row.get('disease'):g.add((n, KZ.claimDisease, entity(row['disease'], row.get('problem_class','Disease'))))
        if row.get('symptom'):g.add((n, KZ.claimSymptom, entity(row['symptom'], 'Symptom')))
        if row.get('variety'):g.add((n, KZ.claimVariety, entity(row['variety'], 'SeedVariety', crop)))
        for province in row.get('provinces', []):
            g.add((n, KZ.appliesInProvince, next(p for p in g.subjects(RDFS.label, Literal(province))
                                               if (p, RDF.type, KZ.Province) in g)))
    from kisan.advisory.vocabulary import PHRASES, CROPS, ROMAN, URDU, ROMAN_ALIASES
    for cls,vocabulary in [('Crop',CROPS),('Symptom',PHRASES)]:
        for name,aliases in vocabulary.items():
            nodes=[n for n in g.subjects(RDFS.label,Literal(name)) if cls!='Crop' or '/crop/' in str(n)]
            for node in nodes:
                for alias in aliases:g.add((node,SKOS.altLabel,Literal(alias,lang='ur' if any('\u0600'<=c<='\u06ff' for c in alias) else 'ur-Latn' if alias in ROMAN_ALIASES else 'en')))
                if name in ROMAN:g.add((node,SKOS.altLabel,Literal(ROMAN[name],lang='ur-Latn')))
                if name in URDU:g.add((node,SKOS.altLabel,Literal(URDU[name],lang='ur')))
    return {"sources": len(sources), "claims": len(content['claims'])}
