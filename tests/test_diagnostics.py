"""Behavioral and graph-integrity checks for crop investigations, not field accuracy."""
from io import BytesIO
from types import SimpleNamespace
import importlib.util
from pathlib import Path
import pytest
from PIL import Image
from rdflib import Graph
from pyshacl import validate
from kisan.advisory.context import FarmContext
from kisan.advisory.engine import AdvisoryEngine
from kisan.advisory.service import AdvisoryService
from kisan.advisory.store import SessionStore
from kisan.advisory.vocabulary import observations
from kisan.common import KZ,RDF,ONTOLOGY_TTL,SHAPES_TTL,load_graph
from kisan.qa.kg import get_kg

@pytest.fixture(scope='module')
def engine():return AdvisoryEngine(get_kg())
@pytest.fixture
def service(tmp_path):return AdvisoryService(SimpleNamespace(kg=get_kg()),SessionStore(tmp_path/'cases.sqlite'))

def test_intents_do_not_regress_for_non_latin_aliases(engine):
 assert engine.intent('What can I grow?')=='crops'
 assert engine.intent('Fertilizer guidance')=='fertilizer'
 assert engine.intent('What management for leaf curling?')=='management'

@pytest.mark.parametrize('text,state',[('no yellow stripes','absent'),('peeli lakeerain nahi hain','absent'),('peeli lakeerain hain','present'),('not sure about yellow stripes','unknown'),('yellow stripes ka pata nahi','unknown')])
def test_observation_polarity(text,state):assert observations(text)['yellow stripes']==state

def test_roman_and_urdu_crop_symptoms(engine):
 for q in ['Mere gandum ke patton par peeli lakeerain hain','گندم کے پتے پر پیلی دھاریاں ہیں']:
  r=engine.evaluate(q,FarmContext(language='ur-Latn'))
  assert r['context']['crop']=='Wheat' and r['intent']=='diagnose' and r['candidates']
  assert r['localized_summary'] and 'tasdeeq' in r['candidates'][0]['display_reason']

@pytest.mark.parametrize('crop,symptom,target',[('Tomato','concentric rings','early blight'),('Potato','white growth underneath','late blight'),('Tomato','dark blossom-end patch','blossom-end rot'),('Tomato','fine webbing','spider mites'),('Potato','black stem base','blackleg')])
def test_sourced_crop_specific_differentials(engine,crop,symptom,target):
 r=engine.evaluate('Investigate symptoms',FarmContext(crop=crop,symptoms=[symptom]))
 assert r['candidates'][0]['name']==target
 assert r['candidates'][0]['state']=='possible'
 assert r['candidates'][0]['evidence_ids']
 assert r['next_steps']
 assert r['sparql_queries'][0].startswith('PREFIX')


def test_negative_evidence_changes_ranking_without_claiming_impossibility(engine):
 r=engine.evaluate('Investigate symptoms',FarmContext(crop='Potato',symptoms=['brown leaf spots'],absent_symptoms=['concentric rings']))
 assert r['candidates'][0]['name']=='late blight'
 early=next(c for c in r['candidates'] if c['name']=='early blight')
 assert early['contradicting']==['concentric rings'] and early['state']=='possible'


def test_followup_answers_are_persisted_and_unknown_not_repeated(service):
 sid=service.create({'crop':'Tomato','symptoms':['brown leaf spots'],'language':'ur-Latn'})['session_id']
 first=service.ask(sid,'Investigate symptoms');target=first['follow_up_action']['target']
 second=service.ask(sid,'Pata nahi')
 assert target in second['context']['uncertain_symptoms']
 assert second['follow_up_action']['target']!=target
 target2=second['follow_up_action']['target'];third=service.ask(sid,'Nahi')
 assert target2 in third['context']['absent_symptoms'] and target2 not in third['context']['symptoms']


def test_crop_change_case_identity_is_consistent_and_photo_does_not_leak(service):
 sid=service.create({'crop':'Tomato','symptoms':['brown leaf spots']})['session_id']
 old=service.store.get(sid)[0].case_id;service.store.image(sid,{'status':'candidate','crop':'Tomato','problem':'late blight'})
 result=service.ask(sid,'My potato has concentric rings')
 assert result['context']['case_id']==service.store.get(sid)[0].case_id
 assert result['context']['case_id']!=old and result.get('image_assessment') is None
 assert 'brown leaf spots' not in result['context']['symptoms']
 restored=service.store.select_case(sid,old)
 assert restored.crop=='Tomato' and service.store.image(sid)['problem']=='late blight'
 new=service.store.select_case(sid);assert new.symptoms==[] and new.case_id!=old
 assert len(service.store.cases(sid))==3


def test_cases_are_isolated_between_sessions(service):
 a=service.create({'crop':'Tomato'})['session_id'];b=service.create({'crop':'Potato'})['session_id']
 with pytest.raises(KeyError):service.store.select_case(b,service.store.get(a)[0].case_id)


def test_observations_hypotheses_and_predictions_remain_distinct_rdf(engine):
 image={'status':'candidate','crop':'Tomato','problem':'early blight','label':'Early blight','score':.995,'revision':'test-version','image_sha256':'a'*64}
 r=engine.evaluate('Investigate symptoms',FarmContext(crop='Tomato',symptoms=['brown leaf spots'],absent_symptoms=['white growth underneath']),image=image)
 g=Graph().parse(data=r['trace_ttl'],format='turtle')
 assert len(set(g.subjects(RDF.type,KZ.Observation)))==2
 assert all('.' not in str(value).split('T')[-1] for value in g.objects(None,KZ.recordedAt))
 assert list(g.subjects(RDF.type,KZ.DiagnosticHypothesis)) and list(g.subjects(RDF.type,KZ.ImagePrediction))
 conforms,_,report=validate(g,shacl_graph=load_graph(SHAPES_TTL),ont_graph=load_graph(ONTOLOGY_TTL),inference='rdfs')
 assert conforms,report


def test_unsupported_and_low_score_photos_do_not_supply_evidence(engine):
 for status in ['uncertain','unsupported_label','crop_mismatch','no_supported_disease_label']:
  r=engine.evaluate('Investigate symptoms',FarmContext(crop='Tomato'),image={'status':status,'crop':'Tomato','problem':'late blight'})
  assert not r['candidates']


def test_no_new_planting_or_treatment_coverage_is_implied(engine):
 assert not engine.evaluate('What can I grow?',FarmContext(crop='Tomato',province='Punjab',date='2026-06-07'))['candidates']
 assert not engine.evaluate('Which fungicide should I spray?',FarmContext(crop='Potato',problem='late blight'))['candidates']


def test_full_plant_claim_is_not_dropped_for_root_observation(engine):
 r=engine.evaluate('Investigate symptoms',FarmContext(crop='Cotton',plant_part='root',symptoms=['sudden wilting']))
 assert any(c['name']=='root rot' for c in r['candidates'])


def test_context_rejects_conflicting_observation_states():
 with pytest.raises(ValueError):FarmContext.from_dict({'symptoms':['yellow stripes'],'absent_symptoms':['yellow stripes']})


def test_image_input_validation_and_real_cpu_inference():
 pytest.importorskip('onnxruntime')
 from kisan.advisory.images import predict,MODEL_DIR
 if not (MODEL_DIR/'model.onnx').exists():pytest.skip('Pinned model not installed')
 with pytest.raises(ValueError):predict(b'not an image','Tomato')
 with pytest.raises(ValueError):predict(b'anything','Wheat')
 image=BytesIO();Image.new('RGB',(224,224),(90,130,70)).save(image,format='PNG')
 r=predict(image.getvalue(),'Tomato')
 assert r['revision'] and 0<=r['score']<=1 and len(r['top_predictions'])==3
 assert r['status'] in {'candidate','uncertain','crop_mismatch','unsupported_label','no_supported_disease_label'}
 # A synthetic image is a runtime smoke check, not an agricultural accuracy evaluation.


def test_http_image_case_and_trace_contract(service):
 from fastapi.testclient import TestClient
 spec=importlib.util.spec_from_file_location('doctor_web',Path('web/server.py'));web=importlib.util.module_from_spec(spec);spec.loader.exec_module(web)
 web._qa=service.qa;web._advisor=service
 with TestClient(web.app) as client:
  sid=client.post('/api/session',json={'context':{'crop':'Tomato','symptoms':['concentric rings']}}).json()['session_id']
  assert client.get(f'/api/session/{sid}/cases').json()['cases']
  result=client.post('/api/ask',json={'session_id':sid,'question':'Investigate symptoms'});assert result.status_code==200,result.text
  assert result.json()['candidates'][0]['name']=='early blight'
  assert client.post(f'/api/session/{sid}/image',files={'file':('bad.jpg',b'invalid','image/jpeg')}).status_code==422
  from kisan.advisory.images import availability
  if availability()['ready']:
   file=BytesIO();Image.new('RGB',(224,224),(90,130,70)).save(file,format='JPEG')
   uploaded=client.post(f'/api/session/{sid}/image',files={'file':('leaf.jpg',file.getvalue(),'image/jpeg')})
   assert uploaded.status_code==200,uploaded.text
   assert client.get(f'/api/session/{sid}/history').json()['image']['image_sha256']
   assessed=client.post('/api/ask',json={'session_id':sid,'question':'Investigate symptoms'}).json()
   assert assessed['image_assessment']['revision'] and assessed['candidates']
  assert client.delete(f'/api/session/{sid}/image').json()['cleared']
  new=client.post(f'/api/session/{sid}/cases',json={}).json()['context'];assert new['crop']==''


def test_explanation_cannot_restore_another_case(service):
 sid=service.create({'crop':'Tomato','symptoms':['concentric rings']})['session_id']
 service.ask(sid,'Investigate symptoms')
 new=service.store.select_case(sid)
 result=service.ask(sid,'Why?')
 assert result['context']['case_id']==new.case_id and result['context']['crop']==''


def test_unicode_context_alias_does_not_match_every_crop(engine):
 assert engine.kg.label(engine.node('گندم','Crop'))=='Wheat'
 assert engine.node('نامعلوم','Crop') is None
 assert not engine.same_problem(engine.node('stripe rust','Disease'),None)


def test_crop_age_followup_does_not_repeat_after_answer(service):
 sid=service.create({'crop':'Wheat','symptoms':['yellow stripes']})['session_id']
 r=service.ask(sid,'Investigate symptoms');assert r['follow_up_field']=='crop_age'
 r=service.ask(sid,'30 days');assert r['context']['crop_age']=='30 days'
 assert r.get('follow_up_field')!='crop_age'


def test_client_context_patch_cannot_replace_server_case_identity():
 ctx=FarmContext(crop='Tomato')
 assert ctx.update({'case_id':'invented'}).case_id==ctx.case_id
