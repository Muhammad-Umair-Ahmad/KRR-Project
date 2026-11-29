"""Connected farmer journey, open-world gaps and provenance regressions."""
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from rdflib import Graph, Literal, URIRef
from rdflib.namespace import RDF

from kisan.advisory.context import FarmContext
from kisan.advisory.engine import AdvisoryEngine
from kisan.advisory.service import AdvisoryService
from kisan.advisory.store import SessionStore
from kisan.common import KZ, ONTOLOGY_TTL, SHAPES_TTL, load_graph
from kisan.qa.kg import get_kg
from kisan.qa.llm import LLM, load_config


@pytest.fixture(scope='module')
def engine():return AdvisoryEngine(get_kg())


@pytest.fixture
def service(tmp_path):
    cfg=load_config();cfg['llm']['backend']='offline'
    return AdvisoryService(SimpleNamespace(kg=get_kg(),llm=LLM(cfg)),SessionStore(tmp_path/'farm.sqlite3'))


def test_full_farmer_journey_and_session_restore(service):
    sid=service.create({'province':'Punjab','date':'2026-06-07','irrigation':'irrigated'})['session_id']
    r=service.ask(sid,'What can I grow?')
    assert {c['name'] for c in r['candidates']}=={'Cotton','Rice'}
    assert any(c['name']=='Wheat' for c in r['excluded'])
    r=service.ask(sid,'Which varieties match?',{'crop':'Rice'})
    assert r['candidates'] and all('Historical' in ' '.join(c['limitations']) for c in r['candidates'])
    r=service.ask(sid,'My leaves have diamond shaped spots',{'stage':'tillering'})
    assert any(c['name']=='rice blast' for c in r['candidates'])
    assert all(c['state']=='possible' for c in r['candidates'])
    r=service.ask(sid,'What management information is available?',{'problem':'rice blast'})
    assert any('Certified seed' in c['name'] for c in r['candidates'])
    r=service.ask(sid,'Which fungicide should I spray?')
    assert not r['candidates'] and r['knowledge_state']=='unknown' and r['authorization_records_loaded']==0
    reloaded=AdvisoryService(service.qa,SessionStore(service.store.path))
    assert reloaded.store.get(sid)[0].crop=='Rice'
    assert len(reloaded.store.history(sid))==5
    assert 'urn:kisan:decision:' in r['trace_ttl']


def test_context_isolation_clear_and_crop_change(service):
    a=service.create({'crop':'Wheat','symptoms':['yellow stripes'],'variety':'AS-2002'})['session_id']
    b=service.create({'crop':'Cotton'})['session_id']
    service.update(a,{'crop':'Rice'})
    ctx,_=service.store.get(a)
    assert ctx.symptoms==[] and ctx.variety==''
    assert service.store.get(b)[0].crop=='Cotton'
    service.store.delete(a)
    with pytest.raises(KeyError):service.store.get(a)
    assert service.store.get(b)[0].crop=='Cotton'


def test_pending_question_continues_with_short_answer(service):
    sid=service.create()['session_id']
    assert service.ask(sid,'What can I grow?')['status']=='needs_clarification'
    r=service.ask(sid,'Punjab')
    assert r['intent']=='crops' and r['status']=='needs_clarification'
    r=service.ask(sid,'2026-06-07')
    assert {c['name'] for c in r['candidates']}=={'Cotton','Rice'}


def test_why_potato_symptoms_do_not_reuse_previous_wheat_varieties(service):
    sid=service.create({'crop':'Wheat','province':'Punjab','zone':'Central Punjab'})['session_id']
    previous=service.ask(sid,'Which varieties match my farm?',generate=False)
    assert previous['candidates']
    result=service.ask(sid,'why does my my potato leaves turing yellow with holes',generate=False)
    assert result['intent']=='diagnose' and result['context']['crop']=='Potato'
    assert result['context']['case_id']!=previous['context']['case_id']
    assert set(result['context']['symptoms'])=={'yellow leaves','holes in leaves'}
    assert not any(c['name'] in {'AS-2002','Auqab 2000','Bhakar 2001'} for c in result['candidates'])
    assert not any('Wheat variety' in e['statement'] for e in result['evidence'])
    assert any('holes in leaves' in gap for gap in result['gaps'])


def test_unmatched_symptom_does_not_display_an_invented_model_cause(service,monkeypatch):
    sid=service.create({'crop':'Potato'})['session_id']
    monkeypatch.setattr(service.qa.llm,'backend','ollama')
    invented='Holes confirm a fungal infection. Apply an invented treatment.'
    monkeypatch.setattr(service.qa.llm,'chat',lambda *args:invented)
    result=service.ask(sid,'Why are my potato leaves turning yellow with holes?')
    assert result['conversation']['status']=='evidence_fallback'
    assert result['conversation']['raw_model_output']==invented
    assert invented not in result['answer']
    assert 'does not establish a cause for: holes in leaves' in result['answer']
    assert 'clear leaf photo' in result['answer']


def test_explanation_has_fresh_trace_and_does_not_reuse_old_model_text(service):
    sid=service.create({'crop':'Wheat','province':'Punjab','date':'2026-06-07'})['session_id']
    previous=service.ask(sid,'What can I grow?',generate=False)
    result=service.ask(sid,'Why?',generate=False)
    assert result['decision_id']!=previous['decision_id']
    assert result['decision_id'] in result['trace_ttl']
    assert result['question']=='Why?' and result['candidates']==previous['candidates']


def test_month_question_retains_year_and_does_not_use_saved_day(service):
    sid=service.create({'date':'2026-11-29'})['session_id']
    r=service.ask(sid,'what to grow in september 2027',generate=False)
    assert r['context']['planning_month']=='2027-09' and r['context']['date']==''
    assert 'not contain enough evidence' not in r['answer']
    r=service.ask(sid,'Punjab',generate=False)
    assert r['intent']=='crops' and r['context']['planning_month']=='2027-09'
    # October wheat windows cannot match September merely because a saved day exists.
    assert all(c['name']!='Wheat' for c in r['candidates'])
    r=service.ask(sid,'What can I grow on 2027-06-07?',generate=False)
    assert r['context']['date']=='2027-06-07' and not r['context']['planning_month']
    assert {c['name'] for c in r['candidates']}=={'Cotton','Rice'}


def test_general_llm_answer_without_graph_evidence(service,monkeypatch):
    sid=service.create()['session_id']
    monkeypatch.setattr(service.qa.llm,'backend','ollama')
    calls=[]
    def chat(system,user):
        calls.append(json.loads(user))
        return 'General guidance: sowing depends on your location. Which province is your farm in? [E999]'
    monkeypatch.setattr(service.qa.llm,'chat',chat)
    r=service.ask(sid,'What to grow in September 2027?')
    assert calls and r['conversation']['mode']=='general'
    assert not r['evidence'] and not r['candidates'] and '[E999]' not in r['answer']
    assert r['answer'].startswith('General guidance:') and r['status']=='needs_clarification'
    assert service.store.history(sid)[-1]['result']['conversation']['model']==service.qa.llm.name


def test_llm_failure_keeps_graph_and_follow_up(service,monkeypatch):
    sid=service.create()['session_id']
    monkeypatch.setattr(service.qa.llm,'backend','ollama')
    def fail(*args):raise TimeoutError()
    monkeypatch.setattr(service.qa.llm,'chat',fail)
    r=service.ask(sid,'What can I grow?')
    assert r['conversation']['status']=='unavailable' and r['follow_up']
    assert r['answer']==r['rule_answer']


def test_new_general_question_does_not_resume_pending_crops(service,monkeypatch):
    sid=service.create()['session_id']
    service.ask(sid,'What can I grow?',generate=False)
    monkeypatch.setattr(service.qa.llm,'backend','ollama')
    def chat(system,user):
        data=json.loads(user)
        assert data['question']=='What is photosynthesis?' and 'previous_question' not in data and 'farm_context' not in data
        return 'General guidance: photosynthesis lets plants use light to make sugars.'
    monkeypatch.setattr(service.qa.llm,'chat',chat)
    r=service.ask(sid,'What is photosynthesis?')
    assert 'photosynthesis' in r['answer'] and r['conversation']['status']=='generated'


@pytest.mark.parametrize('ctx',[{'date':'2026-02-30'},{'irrigation':'maybe'},{'units':'bucket'},{'soil_test':'yes'},{'symptoms':'yellow'},{'extra':'x'}])
def test_invalid_context_rejected(ctx):
    with pytest.raises((ValueError,TypeError)):FarmContext.from_dict(ctx)


def test_scope_and_unknown_geography(engine):
    for ctx in [dict(crop='Potato',province='Punjab',date='2026-06-07'),dict(crop='Wheat',province='Balochistan',date='2026-06-07'),dict(crop='Wheat',district='Lahore',date='2026-06-07')]:
        r=engine.evaluate('What can I grow?',FarmContext.from_dict(ctx))
        assert not r['candidates'] and (r['gaps'] or r['follow_up'])


def test_district_alias_preserves_zone_granularity(engine):
    r=engine.evaluate('What can I grow?',FarmContext.from_dict(dict(district='Faisalabad',date='2026-06-07')))
    assert {c['name'] for c in r['candidates']}=={'Rice'}
    assert 'zone-level' in ' '.join(r['gaps'])


def test_resistance_tolerance_and_missing_traits_are_distinct(engine):
    r=engine.evaluate('Which varieties resist root rot?',FarmContext.from_dict(dict(crop='Cotton',province='Punjab',resistance_target='root rot')))
    assert any(c['name'].replace(' ','')=='CIM70' for c in r['candidates'])
    assert any(c['name'].replace(' ','')=='NIAB78' for c in r['unknown'])
    assert not any('NIAB' in c['name'] for c in r['excluded'])


def test_conflicting_resistance_claims_are_not_accepted(engine,monkeypatch):
    claims=list(engine.claims)
    positive=next(c for c in claims if c['type']=='resistance' and c['strength']=='reported_resistant')
    monkeypatch.setattr(engine,'claims',claims+[dict(positive,polarity='opposes')])
    r=engine.evaluate('Which varieties resist root rot?',FarmContext.from_dict(dict(crop='Cotton',province='Punjab',resistance_target='root rot')))
    assert any(c['name'].replace(' ','')=='CIM70' for c in r['conflicts'])
    assert not any(c['name'].replace(' ','')=='CIM70' for c in r['candidates'])


def test_symptom_matching_is_crop_specific_and_not_diagnosis(engine):
    r=engine.evaluate('Investigate symptoms',FarmContext.from_dict(dict(crop='Cotton',symptoms=['diamond shaped spots'])))
    assert not r['candidates']
    r=engine.evaluate('Investigate symptoms',FarmContext.from_dict(dict(crop='Cotton',symptoms=['leaf curling','thickened veins'])))
    assert any('leaf curl' in c['name'] for c in r['candidates'])
    assert all('not a confirmed diagnosis' in ' '.join(c['limitations']) for c in r['candidates'])


def test_management_requires_scoped_conditions(engine):
    unknown=engine.evaluate('Fertilizer guidance',FarmContext.from_dict(dict(crop='Wheat',province='Punjab')))
    assert not unknown['candidates'] and unknown['follow_up']
    scoped=engine.evaluate('Fertilizer guidance',FarmContext.from_dict(dict(crop='Wheat',province='Punjab',irrigation='rainfed',stage='sowing')))
    assert scoped['candidates']
    other=engine.evaluate('Fertilizer guidance',FarmContext.from_dict(dict(crop='Wheat',province='Sindh',irrigation='rainfed',stage='sowing')))
    assert not other['candidates']


def test_maturity_origin_and_unit_conversion(engine):
    r=engine.evaluate('How long to maturity?',FarmContext.from_dict(dict(crop='Rice',province='Punjab',variety='Kissan Basmati')))
    assert any('94 days after transplanting' in c['name'] for c in r['candidates'])
    r=engine.evaluate('What seed rate?',FarmContext.from_dict(dict(crop='Wheat',zone='Central Punjab',units='acre')))
    assert any('48.56 kg/acre' in c['name'] for c in r['candidates'])
    assert any(rule['id']=='UNIT-01' for rule in r['rules'])


def test_denied_symptom_does_not_count_as_positive(engine):
    r=engine.evaluate('There are no yellow stripes',FarmContext.from_dict(dict(crop='Wheat',symptoms=['yellow stripes'])))
    assert r['context']['symptoms']==[]
    assert not r['candidates']


def test_trace_is_rdf_and_passes_recommendation_shapes(engine):
    from pyshacl import validate
    r=engine.evaluate('What can I grow?',FarmContext.from_dict(dict(province='Punjab',date='2026-06-07',irrigation='irrigated')))
    g=Graph().parse(data=r['trace_ttl'],format='turtle')
    conforms,_,report=validate(g,shacl_graph=load_graph(SHAPES_TTL),ont_graph=load_graph(ONTOLOGY_TTL),inference='rdfs')
    assert conforms,report


def test_incomplete_treatment_record_fails_validation():
    from pyshacl import validate
    g=Graph();g.add((URIRef('urn:test:incomplete'),RDF.type,KZ.TreatmentAuthorization))
    conforms,_,_=validate(g,shacl_graph=load_graph(SHAPES_TTL),ont_graph=load_graph(ONTOLOGY_TTL),inference='rdfs')
    assert not conforms


def test_fabricated_model_claim_does_not_replace_authoritative_result(service,monkeypatch):
    sid=service.create({'province':'Punjab','date':'2026-06-07','irrigation':'irrigated'})['session_id']
    monkeypatch.setattr(service.qa.llm,'grounded',lambda *a:('FakeCrop is best and yields 999 kg. [E1]','raw fabricated output'))
    r=service.ask(sid,'What can I grow?',generate=True)
    assert r['explanation']['status']=='evidence_fallback'
    assert 'FakeCrop' not in r['answer'] and 'FakeCrop' not in r['explanation']['text']
    assert r['explanation']['raw_model_output']=='raw fabricated output'


def test_farm_http_sessions_and_rdf_export(service):
    from fastapi.testclient import TestClient
    path=Path(__file__).resolve().parents[1]/'web/server.py'
    spec=importlib.util.spec_from_file_location('farm_web',path);web=importlib.util.module_from_spec(spec);spec.loader.exec_module(web)
    web._qa=service.qa;web._advisor=service
    with TestClient(web.app) as client:
        created=client.post('/api/session',json={'context':{'province':'Punjab','date':'2026-06-07'}})
        sid=created.json()['session_id']
        result=client.post('/api/ask',json={'question':'What can I grow?','session_id':sid})
        assert result.status_code==200,result.text
        r=result.json();assert r['candidates']
        trace=client.get(f"/api/session/{sid}/trace/{r['turn_id']}")
        assert trace.status_code==200 and 'text/turtle' in trace.headers['content-type']
        assert len(Graph().parse(data=trace.text,format='turtle'))>10
        assert client.get(f'/api/session/{sid}/trace/999999').status_code==404
        assert client.post('/api/context',json={'session_id':sid,'context':{'crop':None}}).status_code==422
        assert client.delete(f'/api/session/{sid}').json()['deleted']
        assert client.get(f'/api/session/{sid}/history').status_code==404
