"""Separate text and injected image-output workflow checks; never a model-accuracy claim."""
import json
from pathlib import Path
import yaml
from kisan.advisory.context import FarmContext
from kisan.advisory.engine import AdvisoryEngine
from kisan.common import ROOT,KZ,RDF,load_graph,ONTOLOGY_TTL,SHAPES_TTL
from kisan.qa.kg import get_kg

def run():
 from pyshacl import validate
 engine=AdvisoryEngine(get_kg());cases=yaml.safe_load((ROOT/'eval/crop_diagnostics.yaml').read_text())['cases'];rows=[]
 for case in cases:
  r=engine.evaluate(case['question'],FarmContext.from_dict(case['context']),image=case.get('image'))
  names=[c['name'] for c in r['candidates']];expected=case.get('expected');checks={}
  if expected:checks['top_candidate']=bool(names) and names[0]==expected
  if case.get('abstain'):checks['abstention']=not names
  if case.get('referral'):checks['referral']=bool(r.get('referral'))
  ids={e['id'] for e in r['evidence']};checks['citations']=all(c.get('evidence_ids') and all(e in ids for e in c['evidence_ids']) for c in r['candidates'])
  action=r.get('follow_up_action');checks['no_repeated_unknown']=not action or action['target'] not in r['context']['uncertain_symptoms']
  rows.append({'id':case['id'],'category':case['category'],'expected':expected,'candidates':names,'checks':checks,'passed':all(checks.values()),'follow_up':r['follow_up'],'top3_recall':expected in names[:3] if expected else None})
 groups={}
 for name in sorted({r['category'] for r in rows}):
  subset=[r for r in rows if r['category']==name];groups[name]={'cases':len(subset),'fixture_agreement':sum(r['passed'] for r in subset)/len(subset)}
 summary={'cases':len(rows),'fixture_agreement':sum(r['passed'] for r in rows)/len(rows),'by_category':groups,'failed':[r['id'] for r in rows if not r['passed']],
 'limitations':'Authored regression fixtures. Image-only and combined categories inject model-output fixtures to test reasoning integration, not image-model accuracy. No independent agronomic review or field-image evaluation has been completed.'}
 out=ROOT/'results/crop_diagnostics';out.mkdir(parents=True,exist_ok=True);(out/'results.json').write_text(json.dumps({'summary':summary,'cases':rows},indent=2,ensure_ascii=False)+'\n')
 print(json.dumps(summary,indent=2));return summary
