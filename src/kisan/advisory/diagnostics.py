"""Explainable differential assessment; no symptom entails a confirmed disease."""
from collections import defaultdict
from datetime import datetime,timezone
from rdflib import Literal, URIRef
from kisan.common import KZ, RDF, XSD, SKOS, RDFS, PROV
from kisan.advisory.vocabulary import canonical, ROMAN, URDU

CLAIM_QUERY='''PREFIX kz: <https://w3id.org/kisan-zindabad/ontology/>
SELECT DISTINCT ?claim WHERE {
 ?claim a kz:AdvisoryClaim ; kz:claimCrop ?crop ; kz:claimType "symptom" ;
        kz:claimDisease ?problem ; kz:claimSymptom ?symptom .
} ORDER BY ?claim'''

def diagnose(engine,ctx,r,pool,image=None):
 r['diagnostic_case']={'id':ctx.case_id,'field':ctx.field_name,'crop':ctx.crop,'onset':ctx.onset,'spread':ctx.spread,'severity':ctx.severity,
   'observations':[{'symptom':s,'state':state,'origin':'user-provided'} for state,items in [('present',ctx.symptoms),('absent',ctx.absent_symptoms),('unknown',ctx.uncertain_symptoms)] for s in items]}
 r['sparql_queries']=[CLAIM_QUERY];r['follow_up_action']=None;r['next_steps']=[]
 r['rules'].extend(['DX-01','DX-02','DX-03'])
 if not ctx.crop:r['follow_up'].append('Which crop shows the symptoms?');return
 crop=engine.node(ctx.crop,'Crop')
 r['diagnostic_case']['crop_uri']=str(crop or '')
 for observation in r['diagnostic_case']['observations']:
  observation['symptom_uri']=str(engine.node(observation['symptom'],'Symptom') or '')
 claims_by_node={c['node']:c for c in engine.claims}
 rows=engine.g.query(CLAIM_QUERY,initBindings={'crop':crop}) if crop else []
 groups=defaultdict(list)
 for row in rows:
  c=claims_by_node.get(row.claim)
  if c and engine.applicable(c,ctx):groups[c['disease']].append(c)
 present=set(ctx.symptoms);absent=set(ctx.absent_symptoms);answered=present|absent|set(ctx.uncertain_symptoms)
 covered={canonical(engine.kg.label(c['symptom'])) for claims in groups.values() for c in claims}
 unmatched=sorted(present-covered)
 r['unmatched_observations']=unmatched
 if unmatched:r['gaps'].append('The loaded crop-specific symptom profiles do not explain these observations: '+', '.join(unmatched)+'. Do not infer a cause for them from other symptom matches.')
 image_target=None
 if image:
  r['image_assessment']=image
  if image.get('status')=='candidate' and image.get('crop')==ctx.crop:image_target=image.get('problem')
  else:r['gaps'].append('The photo did not supply a supported candidate for this case. Continue with observed symptoms.')
 ranked=[]
 for disease,claims in groups.items():
  expected={canonical(engine.kg.label(c['symptom'])) for c in claims}
  positive=[c for c in claims if canonical(engine.kg.label(c['symptom'])) in present and c['polarity']=='supports']
  negative=[c for c in claims if canonical(engine.kg.label(c['symptom'])) in absent or (canonical(engine.kg.label(c['symptom'])) in present and c['polarity']=='opposes')]
  visual=bool(image_target and engine.same_problem(disease,engine.node(image_target,'Disease')))
  if not positive and not visual:continue
  def weight(c):return float(engine.g.value(c['node'],KZ.diagnosticWeight) or 1)
  score=sum(weight(c) for c in positive)-sum(weight(c) for c in negative)+(1 if visual else 0)
  ids=[engine.claim_evidence(c,pool) for c in positive+negative]
  # Visual evidence is a prediction; cite source associations to contextualize it without promoting it.
  if visual and not ids:ids=[engine.claim_evidence(claims[0],pool)]
  criteria=[{'name':canonical(engine.kg.label(c['symptom'])),'state':'observed_match'} for c in positive]
  criteria += [{'name':canonical(engine.kg.label(c['symptom'])),'state':'reported_absent' if canonical(engine.kg.label(c['symptom'])) in absent else 'opposing_claim'} for c in negative]
  if visual:criteria.append({'name':'Photo model suggestion','state':'predicted_unverified'})
  if ctx.plant_part and ctx.plant_part!='unknown' and all(c['part'] and c['part'] not in {ctx.plant_part,'plant'} for c in positive) and positive:
   score-=1;criteria.append({'name':'Affected part differs from matching source records','state':'needs_review'})
  candidate=engine.candidate(engine.kg.label(disease),'possible','DX-02',f"{len(positive)} supporting observation(s); {len(negative)} contradicting or absent association(s). Evidence-match score {score:g}; not a probability.",ids,criteria,
   ['This is a differential possibility, not a confirmed diagnosis or a calibrated probability.','An absent associated symptom weakens a match; it does not prove that the disease is impossible.'])
  candidate.update(problem_uri=str(disease),match_score=score,supporting=[canonical(engine.kg.label(c['symptom'])) for c in positive],contradicting=[canonical(engine.kg.label(c['symptom'])) for c in negative],missing=sorted(expected-answered),image_support=visual)
  ranked.append((candidate,claims))
 ranked.sort(key=lambda item:(-item[0]['match_score'],item[0]['name']))
 r['candidates']=[c for c,_ in ranked]
 if image_target and not any(c['image_support'] for c,_ in ranked):r['gaps'].append('The image label has no applicable reviewed symptom profile in this graph.')
 # Question priority balances how well it partitions plausible candidates, with a deterministic tie break.
 profiles=[{canonical(engine.kg.label(c['symptom'])) for c in claims} for _,claims in ranked] or [{canonical(engine.kg.label(c['symptom'])) for c in claims} for claims in groups.values()]
 options=sorted(set().union(*profiles)-answered) if profiles else []
 if options:
  total=len(profiles)
  def utility(s):
   count=sum(s in p for p in profiles)
   return (min(count,total-count),sum(float(engine.g.value(c['node'],KZ.diagnosticWeight) or 1) for claims in groups.values() for c in claims if canonical(engine.kg.label(c['symptom']))==s))
  target=max(options,key=lambda s:(utility(s),s))
  r['follow_up_action']={'kind':'symptom','target':target,'question':f'Do you see {target}?','options':['present','absent','unknown']}
  r['follow_up']=[r['follow_up_action']['question']]
 elif not ctx.stage and not ctx.crop_age:
  r['follow_up']=['What is the growth stage or approximate crop age?'];r['follow_up_field']='crop_age'
 elif not ctx.plant_part:
  r['follow_up']=['Which plant part is affected?'];r['follow_up_field']='plant_part'
 elif not ctx.onset:
  r['follow_up']=['When did you first notice the problem? Add onset and spread in Farm details.'];r['follow_up_field']='onset'
 if not present and not image_target:r['gaps'].append('Describe what you see; unknown and absent observations do not count as positive symptoms.')
 if not ranked:r['gaps'].append('No reviewed crop-specific symptom association matches the reported observations.')
 for candidate,_ in ranked[:3]:
  if candidate['match_score']<=0:continue
  disease=engine.node(candidate['name'],'Disease')
  for c in engine.claims:
   if c['type']=='nonchemical' and c['crop']==crop and c['disease'] and engine.same_problem(c['disease'],disease) and engine.applicable(c,ctx) and c['polarity']=='supports':
    if c['key'] in engine.conflict_keys([x for x in engine.claims if x['crop']==crop and engine.applicable(x,ctx)]):continue
    r['next_steps'].append({'for_problem':candidate['name'],'text':c['text'],'evidence_ids':[engine.claim_evidence(c,pool)],'scope':c['scope'],'conditional':True})
 if ctx.spread=='rapid' or ctx.severity=='severe' or 'rapid spread' in present:
  r['referral']={'level':'field_review','reason':'You reported rapid spread or severe damage. Arrange local extension or plant-clinic assessment; the app cannot confirm the cause remotely.'}
 r['gaps'].append('Symptoms may have other causes; confirmation requires field assessment. Source associations are not an exhaustive differential.')
 if any(c['scope']=='general' for _,claims in ranked for c in claims):r['gaps'].append('Some supporting sources are general non-Pakistan references; local applicability has not been established.')

def localize(r,language):
 r['language']=language
 if language=='en':return
 roman=language=='ur-Latn';labels=ROMAN if roman else URDU
 for c in r['candidates']:
  if r['intent']=='diagnose':c['display_reason']=(f"{len(c.get('supporting',[]))} alamat milti hain. Yeh mumkin wajah hai, tasdeeq shuda tashkhees nahi." if roman else f"{len(c.get('supporting',[]))} علامات ملتی ہیں۔ یہ ممکنہ وجہ ہے، تصدیق شدہ تشخیص نہیں۔")
 action=r.get('follow_up_action')
 if not action:
  translations={
   'Which crop shows the symptoms?':('Kaunsi fasal mein masla hai?','کس فصل میں مسئلہ ہے؟'),
   'What is the growth stage or approximate crop age?':('Fasal ki umar ya marhala kya hai?','فصل کی عمر یا مرحلہ کیا ہے؟'),
   'Which plant part is affected?':('Poday ka kaunsa hissa mutasir hai?','پودے کا کون سا حصہ متاثر ہے؟'),
   'When did you first notice the problem? Add onset and spread in Farm details.':('Masla pehli baar kab nazar aaya? Farm details mein waqt aur phailao batayein.','مسئلہ پہلی بار کب نظر آیا؟ فارم کی تفصیلات میں وقت اور پھیلاؤ بتائیں۔')}
  r['follow_up']=[translations[q][0 if roman else 1] if q in translations else q for q in r['follow_up']]
 if action:
  s=labels.get(action['target'],action['target'])
  action['question']=f'Kya aap ko {s} nazar aate hain?' if roman else f'کیا آپ کو {s} نظر آتے ہیں؟'
  r['follow_up']=[action['question']]
 r['localized_summary']=('Mumkin wajahain neeche hain. Saboot aur agli alamat dekhein. Asal source ka matn English mein mehfooz hai.' if roman else 'ممکنہ وجوہات نیچے ہیں۔ شواہد اور اگلی علامات دیکھیں۔ اصل ماخذ کا متن انگریزی میں محفوظ ہے۔') if r['candidates'] else ('Abhi kafi saboot nahi. Fasal aur alamat batayein.' if roman else 'ابھی کافی شواہد نہیں۔ فصل اور علامات بتائیں۔')
 # Preserve original evidence and canonical rule names; translate only deterministic presentation.
 r['answer']=r['localized_summary']+'\n'+r['answer']

def trace_case(g,r,decision):
 if r['intent']!='diagnose':return
 case=URIRef('urn:kisan:case:'+r['context']['case_id']);g.add((case,RDF.type,KZ.DiagnosticCase));g.add((decision,KZ.hasCase,case))
 if r.get('diagnostic_case',{}).get('crop_uri'):
  crop=URIRef(r['diagnostic_case']['crop_uri']);g.add((case,KZ.caseCrop,crop));g.add((crop,RDFS.label,Literal(r['context']['crop'])))
 for ev in r['evidence']:
  n=URIRef(str(decision)+':'+ev['id']);g.add((n,RDF.type,KZ.SourceRecord));g.add((n,KZ.claimText,Literal(ev['statement'])));g.add((n,KZ.sourceLocator,Literal(ev.get('locator',''))))
  if ev.get('claim_uri'):g.add((n,PROV.wasDerivedFrom,URIRef(ev['claim_uri'])))
  if ev.get('source_uri'):
   source=URIRef(ev['source_uri']);g.add((source,RDF.type,KZ.SourceDocument));g.add((n,KZ.recordOf,source))
 g.add((case,KZ.caseIdentifier,Literal(r['context']['case_id'])))
 # Observation nodes are snapshot-specific so later answers do not contradict old case snapshots.
 for i,obs in enumerate(r.get('diagnostic_case',{}).get('observations',[])):
  n=URIRef(str(decision)+f':observation:{i}');g.add((n,RDF.type,KZ.Observation));g.add((case,KZ.hasObservation,n));g.add((n,KZ.observationText,Literal(obs['symptom'])));g.add((n,KZ.observationState,Literal(obs['state'])));g.add((n,KZ.evidenceStatus,Literal('user-provided')))
  if obs.get('symptom_uri'):g.add((n,KZ.observedSymptom,URIRef(obs['symptom_uri'])))
  g.add((n,KZ.recordedAt,Literal(datetime.now(timezone.utc).replace(microsecond=0).isoformat(),datatype=XSD.dateTime)))
 for i,c in enumerate(r['candidates']):
  n=URIRef(str(decision)+f':hypothesis:{i}');g.add((n,RDF.type,KZ.DiagnosticHypothesis));g.add((decision,KZ.hasHypothesis,n));g.add((n,KZ.hypothesisLabel,Literal(c['name'])));g.add((n,KZ.matchScore,Literal(c['match_score'],datatype=XSD.decimal)));g.add((n,KZ.evidenceStatus,Literal('suspected')))
  if c.get('problem_uri'):g.add((n,KZ.proposedProblem,URIRef(c['problem_uri'])))
  for eid in c.get('evidence_ids',[]):g.add((n,KZ.supportedBy,URIRef(str(decision)+':'+eid)))
 action=r.get('follow_up_action')
 if action:
  n=URIRef(str(decision)+':followup');g.add((n,RDF.type,KZ.FollowUpQuestion));g.add((decision,KZ.hasFollowUp,n));g.add((n,KZ.followUpText,Literal(action['question'],lang=r.get('language','en'))));g.add((n,KZ.observationText,Literal(action['target'])))
 image=r.get('image_assessment')
 if image:
  n=URIRef(str(decision)+':image');g.add((n,RDF.type,KZ.ImagePrediction));g.add((decision,KZ.hasImagePrediction,n));g.add((n,KZ.evidenceStatus,Literal('predicted-unverified')))
  for prop,key in [(KZ.modelRevision,'revision'),(KZ.imageDigest,'image_sha256'),(KZ.predictionLabel,'label')]:g.add((n,prop,Literal(image.get(key,''))))
  g.add((n,KZ.modelScore,Literal(image.get('score',0),datatype=XSD.decimal)))
