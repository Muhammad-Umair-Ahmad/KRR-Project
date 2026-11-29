"""Competency questions, executable SPARQL, and a machine-readable CQ mapping."""
from .common import ROOT, write_json

PREFIXES = '''PREFIX kz: <https://w3id.org/kisan-zindabad/ontology/>
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
'''

QUERIES = [
('01_planting_on_june_7', 'Which crops have a source-listed sowing window covering June 7, and in which zones?',
 ['filtering'], ['PlantingWindow', 'Crop', 'AgroEcologicalZone'],
 'PlantingWindow → forCrop → Crop; inZone → Zone; startOrdinal/endOrdinal',
 '''SELECT ?cropName ?zoneName ?startMonth ?startDay ?endMonth ?endDay ?window
WHERE {
 ?window a kz:PlantingWindow ; kz:forCrop/rdfs:label ?cropName ; kz:inZone/rdfs:label ?zoneName ;
  kz:startMonth ?startMonth ; kz:startDay ?startDay ; kz:endMonth ?endMonth ; kz:endDay ?endDay ;
  kz:startOrdinal ?start ; kz:endOrdinal ?end ; kz:allYear ?allYear .
 # June 7 is day 159 in reference leap year 2000. Inclusive recurring window.
 FILTER(?allYear || (?start <= ?end && ?start <= 159 && ?end >= 159) ||
        (?start > ?end && (159 >= ?start || 159 <= ?end)))
} ORDER BY ?cropName ?zoneName ?window'''),
('02_calendar_variety_breeder', 'Which wheat varieties listed in a calendar window also occur in the variety workbook, and who bred them?',
 ['multi-hop', 'kg-dependent'], ['PlantingWindow', 'SeedVariety', 'VarietyRecord', 'Organization'],
 'Window → listsVariety → Variety ← describesVariety ← VarietyRecord → bredBy → Organization',
 '''SELECT DISTINCT ?zoneName ?varietyName ?breeder ?status ?calendarRow ?varietyRow
WHERE {
 ?window a kz:PlantingWindow ; kz:forCrop/rdfs:label "Wheat" ;
  kz:inZone/rdfs:label ?zoneName ; kz:listsVariety ?variety ; kz:sourceRow ?calendarRow .
 ?variety rdfs:label ?varietyName .
 ?record a kz:VarietyRecord ; kz:describesVariety ?variety ; kz:sourceRow ?varietyRow ;
  kz:statusCode ?status ; kz:bredBy/rdfs:label ?breeder .
} ORDER BY ?zoneName ?varietyName ?varietyRow'''),
('03_wheat_variety_details', 'Which wheat varieties are listed, with their status and optional registration year?',
 ['basic', 'optional'], ['VarietyRecord', 'SeedVariety', 'Crop'],
 'VarietyRecord → forCrop; describesVariety; OPTIONAL registrationYear',
 '''SELECT ?name ?status ?release ?registration ?row
WHERE {
 ?record a kz:VarietyRecord ; kz:forCrop/rdfs:label "Wheat" ;
  kz:describesVariety/rdfs:label ?name ; kz:statusCode ?status ; kz:sourceRow ?row .
 OPTIONAL { ?record kz:releaseYear ?release }
 OPTIONAL { ?record kz:registrationYear ?registration }
} ORDER BY ?name ?row'''),
('04_variety_counts', 'How many distinct listed varieties occur for each crop and source status code?',
 ['aggregation'], ['Crop', 'SeedVariety', 'VarietyRecord'],
 'VarietyRecord → forCrop → Crop; COUNT(DISTINCT describesVariety)',
 '''SELECT ?cropName ?status (COUNT(DISTINCT ?variety) AS ?varietyCount)
WHERE {
 ?record a kz:VarietyRecord ; kz:forCrop/rdfs:label ?cropName ;
  kz:describesVariety ?variety ; kz:statusCode ?status .
} GROUP BY ?cropName ?status ORDER BY DESC(?varietyCount) ?cropName ?status'''),
('05_inferred_has_variety', 'Which wheat-to-variety links are obtained through the inverse of varietyOf?',
 ['inference'], ['Crop', 'SeedVariety'],
 'varietyOf owl:inverseOf hasVariety; query hasVariety, which is not explicitly stored',
 '''SELECT DISTINCT ?name ?variety
WHERE { ?crop rdfs:label "Wheat" ; kz:hasVariety ?variety . ?variety rdfs:label ?name }
ORDER BY ?name ?variety'''),
('06_inferred_cereal_crops', 'Which explicitly typed cereals are also inferred to be crops?',
 ['inference'], ['CerealCrop', 'Crop'],
 'CerealCrop rdfs:subClassOf Crop; instances gain rdf:type Crop',
 '''SELECT ?name ?crop
WHERE { ?crop a kz:CerealCrop ; a kz:Crop ; rdfs:label ?name }
ORDER BY ?name'''),
('07_qa_disease_mentions', 'Which disease terms co-occur with wheat in unvalidated Q&A records?',
 ['multi-hop', 'aggregation'], ['QAPair', 'Crop', 'Disease'],
 'QAPair → mentionsCrop → Crop; mentionsDisease → Disease; co-mention is not diagnosis',
 '''SELECT ?diseaseName (COUNT(DISTINCT ?qa) AS ?recordCount)
WHERE {
 ?qa a kz:QAPair ; kz:mentionsCrop/rdfs:label "Wheat" ;
  kz:mentionsDisease/rdfs:label ?diseaseName ; kz:evidenceStatus "unvalidated-qa" .
} GROUP BY ?diseaseName ORDER BY DESC(?recordCount) ?diseaseName'''),
('08_inferred_mentions', 'Which general entity mentions can be inferred from wheat crop mentions?',
 ['inference'], ['QAPair', 'Crop'],
 'mentionsCrop rdfs:subPropertyOf mentionsEntity; mentionsEntity absent from explicit A-Box',
 '''SELECT ?qa ?question
WHERE { ?qa a kz:QAPair ; kz:mentionsEntity/rdfs:label "Wheat" ; kz:question ?question }
ORDER BY ?qa LIMIT 25'''),
('09_qa_to_variety_sources', 'Which variety-list sources can be reached from crops mentioned in the Q&A corpus?',
 ['multi-hop', 'property-path', 'kg-dependent'], ['QAPair', 'Crop', 'SeedVariety', 'VarietyRecord', 'SourceDocument'],
 'QAPair → mentionsCrop → Crop ← varietyOf ← Variety ← describesVariety ← VarietyRecord → recordOf → Source',
 '''SELECT DISTINCT ?sourceName
WHERE {
 { SELECT DISTINCT ?crop WHERE { ?qa a kz:QAPair ; kz:mentionsCrop ?crop } }
 ?crop ^kz:varietyOf/^kz:describesVariety/kz:recordOf ?source .
 ?source rdfs:label ?sourceName .
} ORDER BY ?sourceName'''),
('10_qa_quality_flags', 'Which Q&A records need review because they contain weather templates or encoding issues?',
 ['filtering'], ['QAPair'],
 'QAPair → qualityFlags; FILTER regex',
 '''SELECT ?qa ?question ?flags
WHERE { ?qa a kz:QAPair ; kz:question ?question ; kz:qualityFlags ?flags .
 FILTER(REGEX(?flags, "weather-template|encoding-review")) }
ORDER BY ?qa LIMIT 50'''),
('11_pdf_provenance', 'Which PDF passages mention wheat and exactly which document pages support them?',
 ['multi-hop'], ['DocumentChunk', 'DocumentPage', 'SourceDocument', 'Crop'],
 'Chunk → mentionsCrop → Crop; chunkOf → Page → pageOf → Source',
 '''SELECT ?title ?pageNumber ?chunk ?text
WHERE {
 ?chunk a kz:DocumentChunk ; kz:mentionsCrop/rdfs:label "Wheat" ; kz:text ?text ; kz:chunkOf ?page .
 ?page kz:pageNumber ?pageNumber ; kz:pageOf/rdfs:label ?title .
} ORDER BY ?title ?pageNumber ?chunk LIMIT 30'''),
('12_report_observations', 'What numeric agriculture indicators are reported for Pakistan in 2023–24, with evidence?',
 ['filtering'], ['NumericObservation', 'Location', 'SourceDocument'],
 'Observation → observationLocation → Pakistan; numericValue; period; recordOf',
 '''SELECT ?metric ?value ?unit ?period ?source
WHERE {
 ?observation a kz:NumericObservation ; kz:observationLocation/rdfs:label "Pakistan" ;
  kz:metric ?metric ; kz:numericValue ?value ; kz:unit ?unit ; kz:period ?period ; kz:recordOf/rdfs:label ?source .
 FILTER(?period = "2023-24")
} ORDER BY ?metric'''),
('13_unmatched_calendar_varieties', 'Which calendar variety names lack an exact crop-scoped match in the supplied variety workbook?',
 ['multi-hop', 'kg-dependent', 'filtering'], ['PlantingWindow', 'SeedVariety', 'VarietyRecord'],
 'Window → listsVariety → Variety; FILTER NOT EXISTS VarietyRecord → describesVariety',
 '''SELECT DISTINCT ?cropName ?varietyName
WHERE {
 ?window a kz:PlantingWindow ; kz:forCrop/rdfs:label ?cropName ; kz:listsVariety ?variety .
 ?variety rdfs:label ?varietyName .
 FILTER NOT EXISTS { ?record a kz:VarietyRecord ; kz:describesVariety ?variety }
} ORDER BY ?cropName ?varietyName'''),
('14_source_coverage', 'How many records of each directly stored type are preserved from each source?',
 ['aggregation', 'kg-dependent'], ['SourceDocument', 'SourceRecord'],
 'Records → recordOf → Source; VALUES restricts direct source-record types',
 '''SELECT ?sourceName ?recordType (COUNT(DISTINCT ?record) AS ?recordCount)
WHERE {
 VALUES ?recordType { kz:QAPair kz:SpreadsheetRow kz:PlantingWindow kz:VarietyRecord kz:DocumentPage kz:DocumentChunk kz:NumericObservation }
 ?record a ?recordType ; kz:recordOf/rdfs:label ?sourceName .
} GROUP BY ?sourceName ?recordType ORDER BY ?sourceName ?recordType'''),
('15_wheat_yellow_rust_evidence', 'Which archived records mention both wheat and yellow or stripe rust, and what is their evidence status?',
 ['multi-hop', 'union'], ['QAPair', 'Crop', 'Disease', 'SourceDocument'],
 'QA → mentionsCrop; mentionsDisease → yellow rust UNION stripe rust; recordOf → Source',
 '''SELECT DISTINCT ?qa ?question ?status ?source
WHERE {
 ?qa a kz:QAPair ; kz:mentionsCrop/rdfs:label "Wheat" ; kz:question ?question ;
  kz:evidenceStatus ?status ; kz:recordOf/rdfs:label ?source .
 { ?qa kz:mentionsDisease/rdfs:label "yellow rust" }
 UNION { ?qa kz:mentionsDisease/rdfs:label "stripe rust" }
} ORDER BY ?qa LIMIT 30'''),
]


def run():
    mapping = []
    for name, cq, tags, classes, path, body in QUERIES:
        (ROOT / 'SPARQL_Queries' / f'{name}.rq').write_text(PREFIXES + body + '\n')
        mapping.append({'id': 'CQ' + name[:2], 'question': cq, 'categories': tags,
                        'classes': classes, 'properties_rules_path': path,
                        'query_file': f'SPARQL_Queries/{name}.rq',
                        'inference_required': 'inference' in tags})
    write_json(ROOT / 'Report/competency_questions.json', mapping)


if __name__ == '__main__':
    run()
