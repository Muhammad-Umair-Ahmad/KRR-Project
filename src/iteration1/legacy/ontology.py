"""Build the OWL T-Box; no downloaded ontologies or live imports are required."""
from rdflib import BNode, Literal
from rdflib.namespace import DCTERMS, OWL, RDF, RDFS, SKOS, XSD
from .common import KZ, PROV, graph

CLASSES = {
    'AgriculturalEntity': ('Agricultural entity', None),
    'Crop': ('Crop', 'AgriculturalEntity'),
    'CerealCrop': ('Cereal crop', 'Crop'),
    'SeedVariety': ('Seed variety', 'AgriculturalEntity'),
    'Organization': ('Organization', None),
    'Location': ('Location', None),
    'Country': ('Country', 'Location'),
    'Province': ('Province or territory', 'Location'),
    'AgroEcologicalZone': ('Agroecological zone', 'Location'),
    'SourceDocument': ('Source document', None),
    'SourceRecord': ('Source record', None),
    'SpreadsheetRow': ('Spreadsheet row', 'SourceRecord'),
    'CalendarRecord': ('Crop calendar record', 'SourceRecord'),
    'PlantingWindow': ('Planting window', 'CalendarRecord'),
    'VarietyRecord': ('Variety list record', 'SourceRecord'),
    'QAPair': ('Unvalidated agriculture question and answer', 'SourceRecord'),
    'DocumentPage': ('PDF page text', 'SourceRecord'),
    'DocumentChunk': ('Searchable PDF passage', 'SourceRecord'),
    'Disease': ('Disease term', 'AgriculturalEntity'),
    'Pest': ('Pest term', 'AgriculturalEntity'),
    'Symptom': ('Symptom term', 'AgriculturalEntity'),
    'NumericObservation': ('Source reported numeric observation', 'SourceRecord'),
}

# Domain/range infer types; data validation is supplied separately as SHACL.
OBJECTS = {
    'recordOf': ('SourceRecord', 'SourceDocument'),
    'forCrop': ('SourceRecord', 'Crop'),
    'inZone': ('CalendarRecord', 'AgroEcologicalZone'),
    'inCountry': ('Location', 'Country'),
    'locatedIn': ('Location', 'Location'),
    'varietyOf': ('SeedVariety', 'Crop'),
    'hasVariety': ('Crop', 'SeedVariety'),
    'describesVariety': ('VarietyRecord', 'SeedVariety'),
    'bredBy': ('VarietyRecord', 'Organization'),
    'listedForRegion': ('VarietyRecord', 'Location'),
    'mentionsEntity': ('SourceRecord', 'AgriculturalEntity'),
    'mentionsCrop': ('SourceRecord', 'Crop'),
    'mentionsDisease': ('SourceRecord', 'Disease'),
    'mentionsPest': ('SourceRecord', 'Pest'),
    'mentionsSymptom': ('SourceRecord', 'Symptom'),
    'listsVariety': ('CalendarRecord', 'SeedVariety'),
    'rawRow': ('SourceRecord', 'SpreadsheetRow'),
    'pageOf': ('DocumentPage', 'SourceDocument'),
    'chunkOf': ('DocumentChunk', 'DocumentPage'),
    'observationLocation': ('NumericObservation', 'Location'),
}

DATATYPES = {
    'sourceRow': XSD.integer, 'sheetName': XSD.string, 'rawJSON': XSD.string,
    'sourcePath': XSD.string, 'sha256': XSD.string, 'sourceURL': XSD.anyURI,
    'evidenceStatus': XSD.string, 'sourceNote': XSD.string,
    'question': XSD.string, 'answer': XSD.string, 'rawQuestion': XSD.string,
    'rawAnswer': XSD.string, 'text': XSD.string, 'pageNumber': XSD.integer,
    'chunkIndex': XSD.integer, 'extractionMethod': XSD.string,
    'startMonth': XSD.integer, 'startDay': XSD.integer,
    'endMonth': XSD.integer, 'endDay': XSD.integer,
    'startOrdinal': XSD.integer, 'endOrdinal': XSD.integer,
    'allYear': XSD.boolean, 'sowingRate': XSD.string, 'sowingRateUnit': XSD.string,
    'growingPeriod': XSD.string, 'growingPeriodUnit': XSD.string,
    'harvestStart': XSD.string, 'harvestEnd': XSD.string,
    'additionalInformation': XSD.string, 'zoneDescription': XSD.string,
    'zonePractices': XSD.string, 'zoneUnits': XSD.string,
    'commentsEN': XSD.string, 'commentsES': XSD.string, 'commentsFR': XSD.string,
    'commentsZH': XSD.string, 'commentsAR': XSD.string, 'commentsRU': XSD.string,
    'statusRaw': XSD.string, 'statusCode': XSD.string,
    'releaseYearRaw': XSD.string, 'registrationYearRaw': XSD.string,
    'releaseYear': XSD.integer, 'registrationYear': XSD.integer,
    'cropHeadingRaw': XSD.string, 'qualityFlags': XSD.string,
    'duplicateOfRow': XSD.integer, 'metric': XSD.string, 'numericValue': XSD.decimal,
    'unit': XSD.string, 'period': XSD.string,
}


def build_schema():
    g = graph()
    onto = KZ['']
    g.add((onto, RDF.type, OWL.Ontology))
    g.add((onto, DCTERMS.title, Literal('Kisan Zindabad agriculture advisory ontology')))
    g.add((onto, OWL.versionInfo, Literal('1.0.0')))
    g.add((onto, RDFS.comment, Literal('Local project namespace; w3id prefix is a design IRI, not a registered resolver. Source statements and text mentions do not establish treatment efficacy or present-day authorization.')))
    g.add((DCTERMS.title, RDF.type, OWL.AnnotationProperty))
    g.add((SKOS.altLabel, RDF.type, OWL.AnnotationProperty))
    g.add((PROV.wasDerivedFrom, RDF.type, OWL.ObjectProperty))
    for name, (label, parent) in CLASSES.items():
        g.add((KZ[name], RDF.type, OWL.Class))
        g.add((KZ[name], RDFS.label, Literal(label, lang='en')))
        if parent:
            g.add((KZ[name], RDFS.subClassOf, KZ[parent]))
    for name, (domain, range_) in OBJECTS.items():
        g.add((KZ[name], RDF.type, OWL.ObjectProperty))
        g.add((KZ[name], RDFS.label, Literal(name)))
        g.add((KZ[name], RDFS.domain, KZ[domain]))
        g.add((KZ[name], RDFS.range, KZ[range_]))
    for name, range_ in DATATYPES.items():
        g.add((KZ[name], RDF.type, OWL.DatatypeProperty))
        g.add((KZ[name], RDFS.label, Literal(name)))
        g.add((KZ[name], RDFS.range, range_))
    for child in ['mentionsCrop', 'mentionsDisease', 'mentionsPest', 'mentionsSymptom']:
        g.add((KZ[child], RDFS.subPropertyOf, KZ.mentionsEntity))
    g.add((KZ.varietyOf, OWL.inverseOf, KZ.hasVariety))
    g.add((KZ.locatedIn, RDF.type, OWL.TransitiveProperty))
    g.add((KZ.inCountry, RDFS.subPropertyOf, KZ.locatedIn))
    g.add((KZ.pageOf, RDFS.subPropertyOf, KZ.recordOf))
    # OWL restrictions describe the intended model; SHACL checks supplied records.
    for cls, prop, target in [('PlantingWindow', 'forCrop', 'Crop'),
                              ('PlantingWindow', 'inZone', 'AgroEcologicalZone'),
                              ('SeedVariety', 'varietyOf', 'Crop')]:
        restriction = BNode(f'restriction-{cls}-{prop}')
        g.add((KZ[cls], RDFS.subClassOf, restriction))
        g.add((restriction, RDF.type, OWL.Restriction))
        g.add((restriction, OWL.onProperty, KZ[prop]))
        g.add((restriction, OWL.someValuesFrom, KZ[target]))
    return g

