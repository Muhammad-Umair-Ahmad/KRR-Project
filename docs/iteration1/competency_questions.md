# Competency questions and graph mapping

These questions describe the implemented graph. Archived co-mentions do not establish diagnosis, treatment, or resistance.

| CQ | Question | Category | Classes | Properties or rule | Query |
|---|---|---|---|---|---|
| CQ01 | Which crops have a source-listed sowing window covering June 7, and in which zones? | filtering | PlantingWindow, Crop, AgroEcologicalZone | PlantingWindow → forCrop → Crop; inZone → Zone; startOrdinal/endOrdinal | SPARQL_Queries/01_planting_on_june_7.rq |
| CQ02 | Which wheat varieties listed in a calendar window also occur in the variety workbook, and who bred them? | multi-hop, kg-dependent | PlantingWindow, SeedVariety, VarietyRecord, Organization | Window → listsVariety → Variety ← describesVariety ← VarietyRecord → bredBy → Organization | SPARQL_Queries/02_calendar_variety_breeder.rq |
| CQ03 | Which wheat varieties are listed, with their status and optional registration year? | basic, optional | VarietyRecord, SeedVariety, Crop | VarietyRecord → forCrop; describesVariety; OPTIONAL registrationYear | SPARQL_Queries/03_wheat_variety_details.rq |
| CQ04 | How many distinct listed varieties occur for each crop and source status code? | aggregation | Crop, SeedVariety, VarietyRecord | VarietyRecord → forCrop → Crop; COUNT(DISTINCT describesVariety) | SPARQL_Queries/04_variety_counts.rq |
| CQ05 | Which wheat-to-variety links are obtained through the inverse of varietyOf? | inference | Crop, SeedVariety | varietyOf owl:inverseOf hasVariety; query hasVariety, which is not explicitly stored | SPARQL_Queries/05_inferred_has_variety.rq |
| CQ06 | Which explicitly typed cereals are also inferred to be crops? | inference | CerealCrop, Crop | CerealCrop rdfs:subClassOf Crop; instances gain rdf:type Crop | SPARQL_Queries/06_inferred_cereal_crops.rq |
| CQ07 | Which disease terms co-occur with wheat in unvalidated Q&A records? | multi-hop, aggregation | QAPair, Crop, Disease | QAPair → mentionsCrop → Crop; mentionsDisease → Disease; co-mention is not diagnosis | SPARQL_Queries/07_qa_disease_mentions.rq |
| CQ08 | Which general entity mentions can be inferred from wheat crop mentions? | inference | QAPair, Crop | mentionsCrop rdfs:subPropertyOf mentionsEntity; mentionsEntity absent from explicit A-Box | SPARQL_Queries/08_inferred_mentions.rq |
| CQ09 | Which variety-list sources can be reached from crops mentioned in the Q&A corpus? | multi-hop, property-path, kg-dependent | QAPair, Crop, SeedVariety, VarietyRecord, SourceDocument | QAPair → mentionsCrop → Crop ← varietyOf ← Variety ← describesVariety ← VarietyRecord → recordOf → Source | SPARQL_Queries/09_qa_to_variety_sources.rq |
| CQ10 | Which Q&A records need review because they contain weather templates or encoding issues? | filtering | QAPair | QAPair → qualityFlags; FILTER regex | SPARQL_Queries/10_qa_quality_flags.rq |
| CQ11 | Which PDF passages mention wheat and exactly which document pages support them? | multi-hop | DocumentChunk, DocumentPage, SourceDocument, Crop | Chunk → mentionsCrop → Crop; chunkOf → Page → pageOf → Source | SPARQL_Queries/11_pdf_provenance.rq |
| CQ12 | What numeric agriculture indicators are reported for Pakistan in 2023–24, with evidence? | filtering | NumericObservation, Location, SourceDocument | Observation → observationLocation → Pakistan; numericValue; period; recordOf | SPARQL_Queries/12_report_observations.rq |
| CQ13 | Which calendar variety names lack an exact crop-scoped match in the supplied variety workbook? | multi-hop, kg-dependent, filtering | PlantingWindow, SeedVariety, VarietyRecord | Window → listsVariety → Variety; FILTER NOT EXISTS VarietyRecord → describesVariety | SPARQL_Queries/13_unmatched_calendar_varieties.rq |
| CQ14 | How many records of each directly stored type are preserved from each source? | aggregation, kg-dependent | SourceDocument, SourceRecord | Records → recordOf → Source; VALUES restricts direct source-record types | SPARQL_Queries/14_source_coverage.rq |
| CQ15 | Which archived records mention both wheat and yellow or stripe rust, and what is their evidence status? | multi-hop, union | QAPair, Crop, Disease, SourceDocument | QA → mentionsCrop; mentionsDisease → yellow rust UNION stripe rust; recordOf → Source | SPARQL_Queries/15_wheat_yellow_rust_evidence.rq |

## Coverage

- Multi-hop: CQ02, CQ07, CQ09, CQ11, CQ13, CQ15.
- Inference: CQ05, CQ06, CQ08.
- Aggregation: CQ04, CQ07, CQ14. Filtering: CQ01, CQ10, CQ12, CQ13.
- Requires local graph content: CQ02, CQ09, CQ13, CQ14.
- SPARQL: basic patterns CQ03; FILTER CQ01; OPTIONAL CQ03; UNION CQ15; aggregation CQ04; property paths CQ09.

## Source limits

District/date planting advice cannot exceed the source agroecological zone granularity. The supplied data does not establish up-to-date Pakistan pesticide labels, crop-stage permissions, preharvest intervals, variety disease resistance, or validated symptom diagnosis. Those proposed questions remain future data requirements rather than fabricated answers.
