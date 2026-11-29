"""Reproducible rule-workflow benchmark; distinct from original LLM CQs."""
from __future__ import annotations
import json
from pathlib import Path
import yaml
from kisan.advisory.engine import AdvisoryEngine
from kisan.advisory.context import FarmContext
from kisan.qa.kg import get_kg


def run(question_path=None):
    root=Path(__file__).resolve().parents[3]
    cases=yaml.safe_load(Path(question_path or root/'eval/farmer_journeys.yaml').read_text())['cases']
    engine=AdvisoryEngine(get_kg());rows=[]
    for case in cases:
        result=engine.evaluate(case['question'],FarmContext.from_dict(case.get('context',{})))
        checks={}
        for group in ('candidates','excluded','unknown','conflicts'):
            names=' '.join(c['name'].casefold() for c in result[group])
            for expected in case.get('expect',{}).get(group,[]):
                checks[f'{group}:{expected}']=expected.casefold() in names
        expected=case.get('expect',{})
        if 'has_candidates' in expected:checks['has_candidates']=bool(result['candidates'])==expected['has_candidates']
        if 'follow_up' in expected:checks['follow_up']=bool(result['follow_up'])==expected['follow_up']
        if 'intent' in expected:checks['intent']=result['intent']==expected['intent']
        ids={e['id'] for e in result['evidence']}
        citations=[i for c in result['candidates'] for i in c.get('evidence_ids',[])]
        backed=sum(bool(c.get('evidence_ids')) and all(i in ids for i in c['evidence_ids']) for c in result['candidates'])
        located=sum(bool(e['source_uri'] and e['locator']) for e in result['evidence'])
        rows.append(dict(id=case['id'],category=case['category'],question=case['question'],context=case.get('context',{}),
            expected=expected,checks=checks,fixture_agreement=all(checks.values()),status=result['status'],intent=result['intent'],
            candidates=[c['name'] for c in result['candidates']],candidate_count=len(result['candidates']),
            backed_candidates=backed,valid_citation_ids=sum(i in ids for i in citations),citation_count=len(citations),
            evidence_count=len(ids),located_evidence=located,follow_up=result['follow_up'],gaps=result['gaps']))
    def ratio(a,b):return round(a/b,4) if b else None
    summary={'question_set':'farmer_journeys','cases':len(rows),'fixture_agreement':ratio(sum(r['fixture_agreement'] for r in rows),len(rows)),
        'retrieval':{'cases_with_candidates':sum(bool(r['candidate_count']) for r in rows),'cases_with_follow_up':sum(bool(r['follow_up']) for r in rows)},
        'citation_integrity':ratio(sum(r['valid_citation_ids'] for r in rows),sum(r['citation_count'] for r in rows)),
        'candidate_evidence_coverage':ratio(sum(r['backed_candidates'] for r in rows),sum(r['candidate_count'] for r in rows)),
        'provenance_locator_coverage':ratio(sum(r['located_evidence'] for r in rows),sum(r['evidence_count'] for r in rows)),
        'completeness_by_status':{status:sum(r['status']==status for r in rows) for status in sorted({r['status'] for r in rows})},
        'refusal_fixture_agreement':ratio(sum(r['fixture_agreement'] for r in rows if r['category']=='refusal'),sum(r['category']=='refusal' for r in rows)),
        'agronomic_correctness':'Independent agronomist review pending; fixture agreement is not a clinical or field accuracy estimate.',
        'llm_semantic_entailment':'Not measured by this deterministic benchmark. Use the original comparative LLM experiment and manual review.',
        'limitations':'Authored regression scenarios, not a random or held-out sample. Unknown data is not a negative agronomic fact.'}
    out=root/'results/farmer_journeys';out.mkdir(parents=True,exist_ok=True)
    (out/'results.json').write_text(json.dumps({'summary':summary,'cases':rows},indent=2,ensure_ascii=False))
    review=['# Independent review worksheet','','This benchmark has no completed independent agronomic review.','','| ID | Decision correct? | Source entails claim? | Answer complete? | Reviewer / notes |','|---|---|---|---|---|']
    review += [f"| {r['id']} | pending | pending | pending | |" for r in rows]
    worksheet=out/'human_review.md'
    if not worksheet.exists():worksheet.write_text('\n'.join(review)+'\n')
    print(json.dumps(summary,indent=2))
    return summary
