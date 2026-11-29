"""Generate reproducible live-demo evidence from the current RDF, sources and reasoner.

Run from the repository root: python scripts/demo_preflight.py
This does not claim that a GraphDB or Protégé UI demonstration has happened.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from rdflib import Graph, Literal, URIRef
from rdflib.namespace import OWL, RDF, RDFS
from kisan.common import INSTANCES, KZ, ONTOLOGY_TTL, RESULTS, load_graph
from kisan.reasoning.symbolic import RULE_TEXT, load_reasoner


def proof(reasoner, triple, ancestors=frozenset()):
    """Require every demonstration inference to terminate in actual explicit premises."""
    row = {'triple': [term.n3() for term in triple], 'explicit': triple in reasoner.explicit}
    if row['explicit']:
        return row
    if triple in ancestors:
        raise ValueError('Cyclic explanation')
    rule = reasoner.inferred[triple]
    premises = reasoner.premises(triple)
    if not premises:
        raise ValueError('Missing rule premises')
    row.update(rule=rule, rule_text=RULE_TEXT[rule],
               premises=[proof(reasoner, t, ancestors | {triple}) for t in premises])
    return row


def main():
    import openpyxl
    explicit = load_graph(INSTANCES)
    onto = load_graph(ONTOLOGY_TTL)
    reasoner = load_reasoner()  # executes reasoning now, rather than trusting a saved count
    wheat = next(explicit.subjects(RDFS.label, Literal('Wheat')))
    examples = []
    for rule, predicate in [('rdfs9-subclass', RDF.type), ('owl-inverse', KZ.hasVariety),
                            ('owl-property-chain', KZ.varietyBredBy)]:
        candidates = sorted((t for t, name in reasoner.inferred.items()
                             if name == rule and t[1] == predicate
                             and (t[0] == wheat if predicate in (RDF.type, KZ.hasVariety) else True)
                             and ((t[0], KZ.varietyOf, wheat) in reasoner.facts if predicate == KZ.varietyBredBy else True)
                             and (t[2] == KZ.Crop if predicate == RDF.type else True)), key=str)
        for triple in candidates:
            try:
                evidence = proof(reasoner, triple)
            except ValueError:
                continue
            # A demo conclusion must be absent from both full and structured explicit sources.
            assert triple not in explicit and triple not in onto
            examples.append(evidence)
            break
        else:
            raise AssertionError(f'No independently supported demo example for {rule}')
    window = URIRef('https://w3id.org/kisan-zindabad/resource/calendar/row-0003')
    raw = explicit.value(window, KZ.rawRow)
    assert raw is not None
    sheet = str(explicit.value(raw, KZ.sheetName))
    row = int(explicit.value(raw, KZ.sourceRow))
    file = ROOT / 'data/raw/Crop_Calendar_Data_All.xlsx'
    manifest = json.loads((ROOT / 'data/raw/source_manifest.json').read_text())
    entry = next(item for item in manifest if item['file'] == file.name)
    assert explicit.value(window, KZ.forCrop) == wheat
    assert str(explicit.value(raw, KZ.recordOf)) == entry['source']
    assert str(explicit.value(window, KZ.recordOf)) == entry['source']
    digest = hashlib.sha256(file.read_bytes()).hexdigest()
    assert digest == entry['sha256']
    wb = openpyxl.load_workbook(file, read_only=True, data_only=True)
    cells = {col: str(wb[sheet][f'{col}{row}'].value) for col in ['B','C','E','F','G','H','J','K']}
    wb.close()
    assert cells['B'] == 'Wheat, bread'
    assert cells['C'] == str(explicit.value(explicit.value(window, KZ.inZone), RDFS.label))
    stored_cells = json.loads(str(explicit.value(raw, KZ.rawJSON)))
    assert all(cells[col] == str(stored_cells[col]) for col in cells)
    for col, prop in [('E', KZ.startDay), ('F', KZ.startMonth), ('G', KZ.endDay), ('H', KZ.endMonth)]:
        assert int(cells[col]) == int(explicit.value(window, prop))
    assert float(cells['J']) == float(explicit.value(window, KZ.sowingRate))
    assert cells['K'] == str(explicit.value(window, KZ.sowingRateUnit))
    fragment = Graph()
    for subject in [window, raw, explicit.value(window, KZ.recordOf), explicit.value(window, KZ.forCrop), explicit.value(window, KZ.inZone)]:
        if subject is not None:
            for triple in explicit.triples((subject, None, None)):
                fragment.add(triple)
    out = RESULTS / 'demo'
    out.mkdir(parents=True, exist_ok=True)
    fragment.serialize(out / 'source_trace.ttl', format='turtle')
    # Inventory is taken from the current TBox, not the historical Iteration 1 model document.
    schema = {name: sorted(str(s) for s in onto.subjects(RDF.type, kind)) for name, kind in
              [('classes', OWL.Class), ('object_properties', OWL.ObjectProperty), ('datatype_properties', OWL.DatatypeProperty)]}
    query_files = sorted((ROOT / 'sparql/queries').glob('*.rq'))
    assert len(query_files) >= 8 and len(explicit) >= 500
    report = {'checked_at_utc': datetime.now(timezone.utc).isoformat(),
              'audited_commit': subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
              'full_instance_triples': len(explicit), 'ontology_triples': len(onto),
              'full_explicit_union_triples': len(explicit + onto),
              'reasoner_structured_explicit_triples': len(reasoner.explicit),
              'reasoner_inferred_delta_triples': len(reasoner.inferred),
              'count_note': 'Full instances include long text. The app/reasoner uses a structured projection; counts have different scopes.',
              'schema': schema, 'queries': [p.name for p in query_files],
              'source_trace': {'file': str(file.relative_to(ROOT)), 'sha256': digest, 'sheet': sheet,
                               'row': row, 'cells': cells, 'window': str(window), 'raw_row': str(raw),
                               'date_and_seed_rate_match_source': True},
              'inference_examples': examples,
              'validation': json.loads((RESULTS / 'validation/validation_summary.json').read_text())}
    (out / 'preflight.json').write_text(json.dumps(report, indent=2) + '\n')
    lines = ['# Current runnable KRR evidence', '',
             f'Full explicit instance graph: **{len(explicit):,} triples**; ontology: **{len(onto):,} triples**.',
             f'Structured reasoner input: **{len(reasoner.explicit):,}**; freshly derived delta: **{len(reasoner.inferred):,}**.',
             'Counts use different graph projections. A stored source assertion is not automatically agricultural truth.', '',
             '## Source to RDF', '', f'Open `{file.relative_to(ROOT)}`, sheet **{sheet}**, row **{row}**.',
             f'Cells: `{json.dumps(cells)}`. File hash matches the manifest; dates and seed rate match RDF.',
             f'Inspect `<{window}>`, its `rawRow` and `recordOf` edges in `source_trace.ttl` or GraphDB.', '',
             '## Three freshly derived facts', '']
    def render(item, depth=0):
        prefix = '  ' * depth + '- '
        lines.append(prefix + ('STORED: ' if item['explicit'] else f"DERIVED ({item['rule']}): ") + '`' + ' '.join(item['triple']) + '`')
        for child in item.get('premises', []):
            render(child, depth + 1)
    for example in examples:
        render(example)
        lines.append('')
    lines += ['Every derived conclusion above is absent from the full explicit graph and has recursively checked premises.',
              'This is the project rule subset, not a complete OWL 2 RL reasoner. HermiT validation scope is recorded in preflight.json.', '',
              '## Query inventory', ''] + [f'- `{p.name}`' for p in query_files]
    (out / 'preflight.md').write_text('\n'.join(lines) + '\n')
    print(f'Wrote {out.relative_to(ROOT)}: source trace, three checked inference proofs, {len(query_files)} queries.')


if __name__ == '__main__':
    main()
