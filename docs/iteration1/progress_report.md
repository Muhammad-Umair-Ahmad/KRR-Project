# Kisan Zindabad iteration one progress report

AI-3001 Knowledge Representation and Reasoning | Fall 2026

Prepared 14 November 2026. Submission and review: 15 November 2026.

Team: Kisan_Zindabad

- Muhammad Umair Ahmad (24i-2545)
- Malaika Malaika (24i-2025)

## Objective and implemented outcome

Kisan Zindabad connects agricultural source records so that Pakistani farmers can trace planting windows and seed-variety information to evidence. Iteration one establishes the RDF knowledge representation, symbolic reasoning, and query foundation. It also includes an executable local advisor for planting-window lookup, variety lookup and source retrieval.

The complete six-file non-image source collection has been ingested into 308,064 explicit instance triples, alongside 324 schema triples. The structured schema and instance subset has 28,610 triples, so the 500-triple requirement is exceeded independently of archived Q&A and PDF text.

A relational database could implement many of these joins. The graph adds a shared explicit schema, composable graph paths, heterogeneous source links and schema-based inference. LLMs alone do not know this local workbook content or its record-level provenance.

## Data coverage and transformation

| Data component | Preserved records | Representation |
|---|---:|---|
| Agriculture Q&A corpus | 25,410 | Original and normalized question/answer fields, source row, quality flags, lexical entity mentions |
| Planting windows | 102 | Crop, exact source zone, sowing dates, rate/units, growth period and multilingual comments |
| Variety list records | 1,267 | Crop-scoped variety, breeding centre, source region, status code and release/registration fields |
| All nonempty spreadsheet rows | 1,649 | Cell-addressed source JSON including summary sheets, headings, footnotes and formulas |
| PDF pages | 205 | Full extracted page text, original PDF, physical page locator |
| PDF passages | 429 | Searchable overlapping text passages linked to their source pages |
| Checked numeric observations | 5 | Metric, value, unit, period, location and exact source page |

The model contains 99 crop concepts and 1,345 crop-scoped seed-variety entities. There are 88 calendar variety mentions with exact normalized matches to workbook variety entities. These counts describe source coverage, not verified present-day recommendations.

All 2,391 duplicate Q&A pairs are retained and flagged. 8,141 Q&A records receive one or more review flags; flagged does not mean every remaining answer is correct. No upstream origin or licence is invented for the merged corpus.

- All 25,410 Q&A rows retained including duplicates; original and normalized fields both stored. CSV locators are logical record numbers including the header, not physical text-file lines.
- All nonempty rows of every worksheet retained as cell-addressed JSON, including formulas, headings, totals and notes.
- Variety crop context follows section headings; repeated rice Basmati entries retain separate source records.
- NWFP/KP/KPK location names normalized to Khyber Pakhtunkhwa; original spelling retained.
- Sweet corn is not equated with grain maize; rapeseed/mustard group is not equated with mustard.
- Exact crop-scoped alphanumeric variety matches join sources; no fuzzy matches are accepted.
- Dates use leap-year 2000 ordinal values for recurring seasonal windows, including cross-year windows.
- Text mentions are lexical candidates only, never crop-disease, resistance, or chemical-treatment assertions.
- PDF pages are fully text-extracted, with original PDFs retained. Tables/images are not all converted to semantic facts.

## Knowledge model and symbolic inference

The T-Box defines 22 meaningful classes, 21 object properties, and 52 datatype properties. The A-Box contains crops, seed varieties, zones, organizations and source-linked records.

Modeling constructs include rdfs:subClassOf, rdfs:subPropertyOf, rdfs:domain, rdfs:range, owl:inverseOf, owl:TransitiveProperty, and existential someValuesFrom restrictions. Domain/range axioms infer types rather than reject data. SHACL separately checks record shapes. No unsupported diagnosis or pesticide-treatment relation is asserted.

The documented local RDFS/OWL rule subset derives 55,076 additional triples. Explicit and inferred statements are separate files. GraphDB is configured for independent OWL2-RL reasoning; inferred.ttl is never imported as explicit data.

Detailed class/property definitions are in ontology_model.md. Three proof traces are in inference_examples.md and Results/inference_examples.json.

## Competency questions and executable results

Fifteen competency questions and their CQ-to-KG mapping are supplied. Six cover multi-hop traversal, three require inference, at least three use aggregation, and four explicitly depend on local graph content. The saved SPARQL demonstrates basic patterns, FILTER, OPTIONAL, UNION, aggregation, multi-hop joins and property paths.

| Query | Result rows | Explicit-only rows for inference contrast |
|---|---:|---:|
| 01_planting_on_june_7.rq | 11 | n.a. |
| 02_calendar_variety_breeder.rq | 23 | n.a. |
| 03_wheat_variety_details.rq | 197 | n.a. |
| 04_variety_counts.rq | 105 | n.a. |
| 05_inferred_has_variety.rq | 225 | 0 |
| 06_inferred_cereal_crops.rq | 8 | 0 |
| 07_qa_disease_mentions.rq | 2 | n.a. |
| 08_inferred_mentions.rq | 25 | 0 |
| 09_qa_to_variety_sources.rq | 1 | n.a. |
| 10_qa_quality_flags.rq | 50 | n.a. |
| 11_pdf_provenance.rq | 30 | n.a. |
| 12_report_observations.rq | 3 | n.a. |
| 13_unmatched_calendar_varieties.rq | 105 | n.a. |
| 14_source_coverage.rq | 13 | n.a. |
| 15_wheat_yellow_rust_evidence.rq | 8 | n.a. |

All result files are actual executions, not illustrative outputs. Query LIMIT clauses cap displayed results where stated in the query. Multiple source spellings may be labels on the same normalized variety entity; record and variety counts use DISTINCT when they are the requested metric.

## Validation and tool demonstrations

- RDFLib parses and queries the complete schema and source graph.
- SHACL validation conforms for calendar, variety, Q&A and PDF-page shapes.
- Coverage checks reconcile all Q&A rows, calendar records, PDF pages and nonempty spreadsheet rows.
- Three inference queries return zero rows on the explicit graph and nonzero rows after reasoning.
- A separate regression suite tests date boundaries, cross-year windows, parameter binding, inference chaining and evidence handling.
- Protégé files include schema-only OWL/RDF/XML and a schema-plus-structured-data OWL file. The full source-text corpus is maintained in GraphDB/RDFLib rather than forced into the ontology editor.
- The installed Protégé OWLAPI and HermiT libraries validate the structured OWL file: OWL 2 DL profile conforms, ontology consistent, zero unsatisfiable named classes. The native file chooser could not be completed through this session; opening the file in the editor remains a manual demo step.
- A real local Qwen model smoke run using retrieved graph evidence is recorded in Results/advisor_llm_demo.json. This is a functionality check, not an LLM factuality benchmark.
- GraphDB repository kisan-zindabad-iteration1 is loaded. 15 queries executed independently; 15 match the RDFLib result sets. Three inference contrasts were checked with infer=false and infer=true.

## Issues and remaining work

The supplied variety workbook has inconsistent Summary and Graphical totals. Both are retained without silently choosing one. The edition of the workbook and date of the calendar export are unverified. Province-like list regions do not establish district-level suitability. Text extraction preserves PDF pages but does not turn every PDF table into structured numeric observations.

The current sources do not establish Pakistan product-label registrations, permitted crop-stage sprays, preharvest intervals, disease-resistance traits or a validated symptom-diagnosis model. A lexical disease co-mention is not a diagnosis. Image datasets are excluded pending teacher discussion.

The local advisor runs without a model API. An optional Ollama evidence verbalizer is implemented and a real local Qwen smoke run is recorded. The 10-question LLM-only versus KG-grounded comparison remains a later milestone; no experiment or human evaluation result is fabricated.

## Individual contributions and acknowledgement

The team supplied the project topic, source collection and responsibility split below. Member 1 and Member 2 follow the supplied member order. The code, generated graph and documentation were prepared with AI assistance in this workspace. Each member must review, reproduce, modify and explain their assigned component before the viva.

| Member | ID | Contribution and responsibility |
|---|---|---|
| Muhammad Umair Ahmad | 24i-2545 | Ontology and reasoning: competency questions and categorization, CQ-to-KG mapping, Protégé knowledge model, T-Box/A-Box, schema constraints, inference examples and ontology documentation. |
| Malaika Malaika | 24i-2025 | RDF and SPARQL implementation: source examination, cleaning, URI conventions, RDF transformation, ontology-instance integration, GraphDB loading and verification, visualization, queries and saved results. |

## Reproduction and evidence

README.md contains installation and execution commands. scripts/build_all.py rebuilds the ontology, RDF, SPARQL queries, local inference and validation results. scripts/graphdb.py imports only explicit schema/data and performs independent server-side checks. Finished reports and visualizations are retained as static outputs; their generators have been removed. Report/demo_and_viva.md provides a demonstration sequence. Dataset/source_manifest.json records source hashes and provenance limitations.

Original source files remain in Data. Their licences and upstream authorship must be checked before public redistribution. The submission ZIP contains the supplied sources for course review; no hosting or publishing is performed.
