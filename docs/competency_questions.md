# Current competency question mapping

These are the 15 original Iteration 1 competency questions, preserved verbatim. Paths below use the consolidated layout. The v1.1 graph extends the original model; Q&A co-mentions remain unvalidated metadata.

| CQ | Original question | Category | Graph path or rule | Current query |
|---|---|---|---|---|
| CQ01 | Which crops have a source-listed sowing window covering June 7, and in which zones? | filtering | PlantingWindow → forCrop → Crop; inZone → Zone; startOrdinal/endOrdinal | [01_planting_on_june_7.rq](../sparql/queries/01_planting_on_june_7.rq) |
| CQ02 | Which wheat varieties listed in a calendar window also occur in the variety workbook, and who bred them? | multi-hop, kg-dependent | Window → listsVariety → Variety ← describesVariety ← VarietyRecord → bredBy → Organization | [02_calendar_variety_breeder.rq](../sparql/queries/02_calendar_variety_breeder.rq) |
| CQ03 | Which wheat varieties are listed, with their status and optional registration year? | basic, optional | VarietyRecord → forCrop; describesVariety; OPTIONAL registrationYear | [03_wheat_variety_details.rq](../sparql/queries/03_wheat_variety_details.rq) |
| CQ04 | How many distinct listed varieties occur for each crop and source status code? | aggregation | VarietyRecord → forCrop → Crop; COUNT(DISTINCT describesVariety) | [04_variety_counts.rq](../sparql/queries/04_variety_counts.rq) |
| CQ05 | Which wheat-to-variety links are obtained through the inverse of varietyOf? | inference | varietyOf owl:inverseOf hasVariety; query hasVariety, which is not explicitly stored | [05_inferred_has_variety.rq](../sparql/queries/05_inferred_has_variety.rq) |
| CQ06 | Which explicitly typed cereals are also inferred to be crops? | inference | CerealCrop rdfs:subClassOf Crop; instances gain rdf:type Crop | [06_inferred_cereal_crops.rq](../sparql/queries/06_inferred_cereal_crops.rq) |
| CQ07 | Which disease terms co-occur with wheat in unvalidated Q&A records? | multi-hop, aggregation | QAPair → mentionsCrop → Crop; mentionsDisease → Disease; co-mention is not diagnosis | [07_qa_disease_mentions.rq](../sparql/queries/07_qa_disease_mentions.rq) |
| CQ08 | Which general entity mentions can be inferred from wheat crop mentions? | inference | mentionsCrop rdfs:subPropertyOf mentionsEntity; mentionsEntity absent from explicit A-Box | [08_inferred_mentions.rq](../sparql/queries/08_inferred_mentions.rq) |
| CQ09 | Which variety-list sources can be reached from crops mentioned in the Q&A corpus? | multi-hop, property-path, kg-dependent | QAPair → mentionsCrop → Crop ← varietyOf ← Variety ← describesVariety ← VarietyRecord → recordOf → Source | [09_qa_to_variety_sources.rq](../sparql/queries/09_qa_to_variety_sources.rq) |
| CQ10 | Which Q&A records need review because they contain weather templates or encoding issues? | filtering | QAPair → qualityFlags; FILTER regex | [10_qa_quality_flags.rq](../sparql/queries/10_qa_quality_flags.rq) |
| CQ11 | Which PDF passages mention wheat and exactly which document pages support them? | multi-hop | Chunk → mentionsCrop → Crop; chunkOf → Page → pageOf → Source | [11_pdf_provenance.rq](../sparql/queries/11_pdf_provenance.rq) |
| CQ12 | What numeric agriculture indicators are reported for Pakistan in 2023–24, with evidence? | filtering | Observation → observationLocation → Pakistan; numericValue; period; recordOf | [12_report_observations.rq](../sparql/queries/12_report_observations.rq) |
| CQ13 | Which calendar variety names lack an exact crop-scoped match in the supplied variety workbook? | multi-hop, kg-dependent, filtering | Window → listsVariety → Variety; FILTER NOT EXISTS VarietyRecord → describesVariety | [13_unmatched_calendar_varieties.rq](../sparql/queries/13_unmatched_calendar_varieties.rq) |
| CQ14 | How many records of each directly stored type are preserved from each source? | aggregation, kg-dependent | Records → recordOf → Source; VALUES restricts direct source-record types | [14_source_coverage.rq](../sparql/queries/14_source_coverage.rq) |
| CQ15 | Which archived records mention both wheat and yellow or stripe rust, and what is their evidence status? | multi-hop, union | QA → mentionsCrop; mentionsDisease → yellow rust UNION stripe rust; recordOf → Source | [15_wheat_yellow_rust_evidence.rq](../sparql/queries/15_wheat_yellow_rust_evidence.rq) |

The required comparison uses ten verbatim questions from this mapping in `eval/questions.yaml`. Additional farmer-facing extensions are preserved separately in `eval/extended_questions.yaml`. Queries run over the graph at runtime; the app does not store fixed demonstration answers.

Original source mapping: `iteration1/competency_questions.json`. Schema and instance paths are `ontology/` and `rdf/`.
