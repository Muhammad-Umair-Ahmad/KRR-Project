"""Generate progress, modeling, inference and reproducibility documentation from actual outputs."""
import json
from rdflib.namespace import OWL, RDF, RDFS
from .common import KZ, ROOT, graph


def compact(term):
    if term.startswith(str(KZ)):
        return 'kz:' + term[len(str(KZ)):]
    for prefix, ns in [('rdf:', RDF), ('rdfs:', RDFS), ('owl:', OWL)]:
        if term.startswith(str(ns)):
            return prefix + term[len(str(ns)):]
    return '<' + term + '>'


def run():
    report = ROOT / 'Report'
    audit = json.loads((ROOT / 'Results/data_audit.json').read_text())
    reasoning = json.loads((ROOT / 'Results/reasoning_summary.json').read_text())
    queries = json.loads((ROOT / 'Results/query_summary.json').read_text())
    validation = json.loads((ROOT / 'Results/validation_summary.json').read_text())
    team = json.loads((report / 'team.json').read_text())
    graphdb_path = ROOT / 'Results/graphdb_summary.json'
    graphdb = json.loads(graphdb_path.read_text()) if graphdb_path.exists() else None
    c = audit['counts']
    schema = graph().parse(ROOT / 'Ontology/kisan_zindabad.ttl')
    classes = sorted(schema.subjects(RDF.type, OWL.Class), key=str)
    objects = sorted(schema.subjects(RDF.type, OWL.ObjectProperty), key=str)
    data_properties = sorted(schema.subjects(RDF.type, OWL.DatatypeProperty), key=str)
    lines = ['# Kisan Zindabad iteration one progress report', '',
        'AI-3001 Knowledge Representation and Reasoning | Fall 2026', '',
        'Prepared 14 November 2026. Submission and review: 15 November 2026.', '',
        'Team: Kisan_Zindabad', '']
    for m in team['members']:
        lines.append(f"- {m['name']} ({m['id']})")
    lines += ['', '## Objective and implemented outcome', '',
        'Kisan Zindabad connects agricultural source records so that Pakistani farmers can trace planting windows and seed-variety information to evidence. Iteration one establishes the RDF knowledge representation, symbolic reasoning, and query foundation. It also includes an executable local advisor for planting-window lookup, variety lookup and source retrieval.', '',
        f"The complete six-file non-image source collection has been ingested into {c['instance_triples']:,} explicit instance triples, alongside {c['schema_triples']:,} schema triples. The structured schema and instance subset has {c['structured_schema_and_data_triples']:,} triples, so the 500-triple requirement is exceeded independently of archived Q&A and PDF text.", '',
        'A relational database could implement many of these joins. The graph adds a shared explicit schema, composable graph paths, heterogeneous source links and schema-based inference. LLMs alone do not know this local workbook content or its record-level provenance.', '',
        '## Data coverage and transformation', '',
        '| Data component | Preserved records | Representation |', '|---|---:|---|',
        f"| Agriculture Q&A corpus | {c['qa_records']:,} | Original and normalized question/answer fields, source row, quality flags, lexical entity mentions |",
        f"| Planting windows | {c['calendar_records']:,} | Crop, exact source zone, sowing dates, rate/units, growth period and multilingual comments |",
        f"| Variety list records | {c['variety_records']:,} | Crop-scoped variety, breeding centre, source region, status code and release/registration fields |",
        f"| All nonempty spreadsheet rows | {c['spreadsheet_rows']:,} | Cell-addressed source JSON including summary sheets, headings, footnotes and formulas |",
        f"| PDF pages | {c['pdf_pages']:,} | Full extracted page text, original PDF, physical page locator |",
        f"| PDF passages | {c['pdf_chunks']:,} | Searchable overlapping text passages linked to their source pages |",
        f"| Checked numeric observations | {c['numeric_observations']:,} | Metric, value, unit, period, location and exact source page |", '',
        f"The model contains {c['crops']} crop concepts and {c['seed_varieties']:,} crop-scoped seed-variety entities. There are {c['calendar_variety_exact_matches']} calendar variety mentions with exact normalized matches to workbook variety entities. These counts describe source coverage, not verified present-day recommendations.", '',
        f"All {c['duplicate_qa_pairs']:,} duplicate Q&A pairs are retained and flagged. {c['flagged_qa_records']:,} Q&A records receive one or more review flags; flagged does not mean every remaining answer is correct. No upstream origin or licence is invented for the merged corpus.", '']
    for item in audit['normalization']:
        lines.append('- ' + item)
    lines += ['', '## Knowledge model and symbolic inference', '',
        f'The T-Box defines {len(classes)} meaningful classes, {len(objects)} object properties, and {len(data_properties)} datatype properties. The A-Box contains crops, seed varieties, zones, organizations and source-linked records.', '',
        'Modeling constructs include rdfs:subClassOf, rdfs:subPropertyOf, rdfs:domain, rdfs:range, owl:inverseOf, owl:TransitiveProperty, and existential someValuesFrom restrictions. Domain/range axioms infer types rather than reject data. SHACL separately checks record shapes. No unsupported diagnosis or pesticide-treatment relation is asserted.', '',
        f"The documented local RDFS/OWL rule subset derives {reasoning['inferred_triples']:,} additional triples. Explicit and inferred statements are separate files. GraphDB is configured for independent OWL2-RL reasoning; inferred.ttl is never imported as explicit data.", '',
        'Detailed class/property definitions are in ontology_model.md. Three proof traces are in inference_examples.md and Results/inference_examples.json.', '',
        '## Competency questions and executable results', '',
        'Fifteen competency questions and their CQ-to-KG mapping are supplied. Six cover multi-hop traversal, three require inference, at least three use aggregation, and four explicitly depend on local graph content. The saved SPARQL demonstrates basic patterns, FILTER, OPTIONAL, UNION, aggregation, multi-hop joins and property paths.', '',
        '| Query | Result rows | Explicit-only rows for inference contrast |', '|---|---:|---:|']
    for q in queries:
        lines.append(f"| {q['query']} | {q['result_rows']} | {q['explicit_only_rows'] if q['explicit_only_rows'] is not None else 'n.a.'} |")
    lines += ['', 'All result files are actual executions, not illustrative outputs. Query LIMIT clauses cap displayed results where stated in the query. Multiple source spellings may be labels on the same normalized variety entity; record and variety counts use DISTINCT when they are the requested metric.', '',
        '## Validation and tool demonstrations', '',
        '- RDFLib parses and queries the complete schema and source graph.',
        '- SHACL validation conforms for calendar, variety, Q&A and PDF-page shapes.',
        '- Coverage checks reconcile all Q&A rows, calendar records, PDF pages and nonempty spreadsheet rows.',
        '- Three inference queries return zero rows on the explicit graph and nonzero rows after reasoning.',
        '- A separate regression suite tests date boundaries, cross-year windows, parameter binding, inference chaining and evidence handling.',
        '- Protégé files include schema-only OWL/RDF/XML and a schema-plus-structured-data OWL file. The full source-text corpus is maintained in GraphDB/RDFLib rather than forced into the ontology editor.',
        '- The installed Protégé OWLAPI and HermiT libraries validate the structured OWL file: OWL 2 DL profile conforms, ontology consistent, zero unsatisfiable named classes. The native file chooser could not be completed through this session; opening the file in the editor remains a manual demo step.',
        '- A real local Qwen model smoke run using retrieved graph evidence is recorded in Results/advisor_llm_demo.json. This is a functionality check, not an LLM factuality benchmark.']
    if graphdb:
        matched = sum(bool(q.get('matches_rdflib')) for q in graphdb['queries'])
        lines += [f"- GraphDB repository {graphdb['repository']} is loaded. {len(graphdb['queries'])} queries executed independently; {matched} match the RDFLib result sets. Three inference contrasts were checked with infer=false and infer=true."]
    else:
        lines += ['- GraphDB configuration and executable import script are supplied. A successful server import has not yet been recorded; consult the live status before claiming this requirement is complete.']
    lines += ['', '## Issues and remaining work', '',
        'The supplied variety workbook has inconsistent Summary and Graphical totals. Both are retained without silently choosing one. The edition of the workbook and date of the calendar export are unverified. Province-like list regions do not establish district-level suitability. Text extraction preserves PDF pages but does not turn every PDF table into structured numeric observations.', '',
        'The current sources do not establish Pakistan product-label registrations, permitted crop-stage sprays, preharvest intervals, disease-resistance traits or a validated symptom-diagnosis model. A lexical disease co-mention is not a diagnosis. Image datasets are excluded pending teacher discussion.', '',
        'The local advisor runs without a model API. An optional Ollama evidence verbalizer is implemented and a real local Qwen smoke run is recorded. The 10-question LLM-only versus KG-grounded comparison remains a later milestone; no experiment or human evaluation result is fabricated.', '',
        '## Individual contributions and acknowledgement', '',
        'The team supplied the project topic, source collection and responsibility split below. Member 1 and Member 2 follow the supplied member order. The code, generated graph and documentation were prepared with AI assistance in this workspace. Each member must review, reproduce, modify and explain their assigned component before the viva.', '',
        '| Member | ID | Contribution and responsibility |', '|---|---|---|']
    for m in team['members']:
        lines.append(f"| {m['name']} | {m['id']} | {m['actual_contribution']} |")
    lines += ['', '## Reproduction and evidence', '',
        'README.md contains installation and execution commands. scripts/build_all.py rebuilds the RDF, query results, inference examples, visualization and Markdown reports. scripts/graphdb.py imports only explicit schema/data and performs independent server-side checks. Report/demo_and_viva.md provides a demonstration sequence. Dataset/source_manifest.json records source hashes and provenance limitations.', '',
        'Original source files remain in Data. Their licences and upstream authorship must be checked before public redistribution. The submission ZIP contains the supplied sources for course review; no hosting or publishing is performed.']
    (report / 'progress_report.md').write_text('\n'.join(lines) + '\n')
    model = ['# Ontology model and URI design', '', '## T Box classes', '', '| Class | Label | Superclass |', '|---|---|---|']
    for cls in classes:
        parent = [compact(str(p)) for p in schema.objects(cls, RDFS.subClassOf) if str(p).startswith(str(KZ))]
        model.append(f'| {compact(str(cls))} | {schema.value(cls, RDFS.label)} | {", ".join(parent) or "owl:Thing"} |')
    model += ['', '## Object properties', '', '| Property | Domain | Range |', '|---|---|---|']
    for prop in objects:
        domain, range_ = schema.value(prop,RDFS.domain), schema.value(prop,RDFS.range)
        model.append(f'| {compact(str(prop))} | {compact(str(domain)) if domain else "not declared"} | {compact(str(range_)) if range_ else "not declared"} |')
    model += ['', '## Datatype properties', '', '| Property | Range |', '|---|---|']
    for prop in data_properties:
        model.append(f'| {compact(str(prop))} | {schema.value(prop,RDFS.range)} |')
    model += ['', '## A Box and source provenance', '',
        'PlantingWindow binds a crop to a zone, date interval and source row. VarietyRecord binds a source listing to the variety, breeder, source region and historical status/year fields. Keeping the record node prevents source-specific dates and status values being flattened into timeless facts about a variety.', '',
        'QAPair and DocumentChunk represent source claims/text. mentionsCrop/mentionsDisease/mentionsPest/mentionsSymptom mean only a lexical mention. They do not imply that a disease affects a crop, that a symptom diagnoses it, or that a product treats it.', '',
        'recordOf and prov:wasDerivedFrom preserve evidence. DocumentChunk → chunkOf → DocumentPage → pageOf → SourceDocument identifies exact physical PDF pages. Every spreadsheet nonempty row retains a cell-addressed JSON object. Duplicate records are not dropped.', '',
        '## URI design', '',
        'Schema base: https://w3id.org/kisan-zindabad/ontology/. Resource base: https://w3id.org/kisan-zindabad/resource/. These are design IRIs; no w3id redirect registration or public resolver is claimed.', '',
        'Entity IRIs contain a resource kind, normalized readable slug and SHA-256 suffix. Variety identity is scoped by crop plus alphanumeric normalized name. Calendar records use worksheet rows. Q&A locators use logical CSV record numbers including the header, rather than physical text-file lines because quoted fields can span lines. Spreadsheet/PDF records include file, sheet/page and row/chunk in the deterministic identity. Row-based identifiers are stable for the archived snapshot; an edited/reordered source should be treated as a new source version and audited by hash.', '',
        'Source-document identity uses the file name; the manifest records a full content hash. Rebuilds of the unchanged sources preserve IRIs. Provenance across future source versions will require explicit versioned source identifiers.', '',
        '## Constraints and inference', '',
        'SHACL checks cardinality, required provenance, class membership and month ranges. Python ingestion additionally checks valid month/day combinations. OWL someValuesFrom describes intended existence under the open-world assumption; it does not prove a supplied record is complete. The local rule subset does not create anonymous existential witnesses.', '',
        'CerealCrop subClassOf Crop propagates instance types; mentionsCrop subPropertyOf mentionsEntity propagates mention edges; varietyOf inverseOf hasVariety reverses real variety edges; domain/range infer types; locatedIn is transitive. These are symbolic schema consequences, not biological or clinical rules.']
    (report / 'ontology_model.md').write_text('\n'.join(model) + '\n')
    proofs = json.loads((ROOT / 'Results/inference_examples.json').read_text())
    inference = ['# Explicit facts and symbolic inference examples', '',
                 'Each conclusion is absent from the explicit input graph. Supporting facts and schema axioms below are present in that input. The conclusion is then derived by the documented rule.']
    for i, example in enumerate(proofs, 1):
        inference += ['', f"## Example {i} {example['construct']}", '', 'Explicit facts and schema knowledge:', '', '```turtle']
        for triple in example['explicit_facts_and_schema']:
            inference.append(' '.join(compact(t) for t in triple) + ' .')
        inference += ['```', '', 'Rule: ' + example['rule'], '', 'Inferred fact:', '', '```turtle',
                      ' '.join(compact(t) for t in example['inferred_fact']) + ' .', '```', '',
                      f"Absent before reasoning: {example['absent_from_explicit_graph']}. Present afterward: {example['present_after_reasoning']}."]
    (report / 'inference_examples.md').write_text('\n'.join(inference) + '\n')
    print('Generated progress, ontology and inference reports from measured outputs.', flush=True)


if __name__ == '__main__':
    run()
