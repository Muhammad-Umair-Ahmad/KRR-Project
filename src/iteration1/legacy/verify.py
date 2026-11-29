"""Execute the submission queries, validate shape/data coverage and save real results."""
from __future__ import annotations

import csv
import json
import time
from io import StringIO

from pyshacl import validate
from rdflib import BNode, Graph, URIRef
from rdflib.namespace import RDF

from .common import KZ, ROOT, graph, load_graph, write_json


def run():
    explicit = load_graph()
    full = graph()
    full += explicit
    full.parse(ROOT / 'RDF_Knowledge_Graph/inferred.ttl')
    output = ROOT / 'Results/rdflib'
    output.mkdir(parents=True, exist_ok=True)
    summary = []
    for p in sorted((ROOT / 'SPARQL_Queries').glob('*.rq')):
        start = time.perf_counter()
        result = full.query(p.read_text())
        rows = list(result)
        cols = [str(v) for v in result.vars]
        with (output / f'{p.stem}.csv').open('w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(cols)
            writer.writerows([[str(v) if v is not None else '' for v in row] for row in rows])
        # Re-execute only inference queries on the explicit graph for a true before/after.
        before = None
        if p.name.startswith(('05_', '06_', '08_')):
            before = len(list(explicit.query(p.read_text())))
            if before != 0 or len(rows) == 0:
                raise AssertionError(f'Inference query {p.name} does not show absence-before/presence-after')
        record = {'query': p.name, 'result_rows': len(rows), 'explicit_only_rows': before,
                  'seconds': round(time.perf_counter() - start, 3), 'status': 'passed'}
        summary.append(record)
        print(record, flush=True)
    write_json(ROOT / 'Results/query_summary.json', summary)
    # Core shape validation and complete QA validation use their original RDF types.
    shapes = Graph().parse(ROOT / 'Ontology/shapes.ttl')
    conforms, report_graph, report_text = validate(explicit, shacl_graph=shapes, inference='none', advanced=False)
    (ROOT / 'Results/shacl_report.txt').write_text(report_text)
    report_graph.serialize(ROOT / 'Results/shacl_report.ttl', format='turtle')
    if not conforms:
        raise AssertionError(report_text)
    audit = json.loads((ROOT / 'Results/data_audit.json').read_text())
    counts = audit['counts']
    checks = {
        'qa_count_matches_original': len(set(explicit.subjects(RDF.type, KZ.QAPair))) == counts['qa_records'] == 25410,
        'calendar_count_matches_original': len(set(explicit.subjects(RDF.type, KZ.PlantingWindow))) == counts['calendar_records'] == 102,
        'pdf_page_count_matches_original': len(set(explicit.subjects(RDF.type, KZ.DocumentPage))) == counts['pdf_pages'] == 205,
        'all_nonempty_spreadsheet_rows_preserved': len(set(explicit.subjects(RDF.type, KZ.SpreadsheetRow))) == counts['spreadsheet_rows'],
        'more_than_500_instance_triples': counts['instance_triples'] >= 500,
        'more_than_500_structured_triples': counts['structured_schema_and_data_triples'] - counts['schema_triples'] >= 500,
        'at_least_eight_queries': len(summary) >= 8,
        'every_query_executed': all(s['status'] == 'passed' for s in summary),
        'every_query_has_results': all(s['result_rows'] > 0 for s in summary),
        'shacl_conforms': bool(conforms),
        'no_asserted_diagnosis_or_treatment': not any('treats' in str(p) or 'diagnoses' in str(p) for p in set(explicit.predicates())),
        'all_sources_present': len(set(explicit.subjects(RDF.type, KZ.SourceDocument))) == 6,
        'all_rdf_subjects_are_iris_or_blank_nodes': all(isinstance(s,(URIRef,BNode)) for s,_,_ in full),
    }
    write_json(ROOT / 'Results/validation_summary.json', checks)
    if not all(checks.values()):
        raise AssertionError(checks)
    print(json.dumps(checks, indent=2), flush=True)


if __name__ == '__main__':
    run()
