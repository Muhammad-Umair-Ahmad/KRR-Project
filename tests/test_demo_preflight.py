"""Demo evidence must be a checked derivation, not a hand-written claim."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest
from rdflib import URIRef


def module(name):
    spec = importlib.util.spec_from_file_location(name, Path('scripts') / f'{name}.py')
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def test_demo_proof_terminates_in_explicit_premises():
    premise = tuple(URIRef('urn:premise:' + str(i)) for i in range(3))
    conclusion = tuple(URIRef('urn:conclusion:' + str(i)) for i in range(3))
    reasoner = SimpleNamespace(explicit={premise}, inferred={conclusion: 'owl-inverse'}, premises=lambda _: [premise])
    result = module('demo_preflight').proof(reasoner, conclusion)
    assert not result['explicit'] and result['premises'][0]['explicit']


def test_demo_proof_rejects_circular_explanation():
    triple = tuple(URIRef('urn:test:' + str(i)) for i in range(3))
    reasoner = SimpleNamespace(explicit=set(), inferred={triple: 'owl-inverse'}, premises=lambda _: [triple])
    with pytest.raises(ValueError, match='Cyclic'):
        module('demo_preflight').proof(reasoner, triple)


def test_graphdb_failure_reports_actionable_server_reason(monkeypatch):
    importer = module('graphdb')
    response = SimpleNamespace(ok=False, status_code=400, text='Critically low disk space!')
    monkeypatch.setattr(importer.requests.Session, 'request', lambda *args, **kwargs: response)
    with pytest.raises(RuntimeError, match='Critically low disk space'):
        importer.run()


def test_turtle_export_keeps_full_graph_and_custom_repository_namespace(tmp_path, monkeypatch):
    from rdflib import Graph
    exporter = module('export_graphdb')
    (tmp_path/'ontology').mkdir(); (tmp_path/'rdf').mkdir(); (tmp_path/'config').mkdir()
    (tmp_path/'ontology/kisan_zindabad.ttl').write_text('<urn:Crop> a <http://www.w3.org/2002/07/owl#Class> .')
    (tmp_path/'rdf/instances.ttl').write_text('<urn:Wheat> a <urn:Crop> .')
    (tmp_path/'config/graphdb.ttl').write_text(Path('config/graphdb.ttl').read_text())
    monkeypatch.setattr(exporter, 'ROOT', tmp_path)
    output=tmp_path/'export'
    result=exporter.export(output,'kisan-review')
    assert result['explicit_triples']==2 and result['round_trip_verified']
    assert len(Graph().parse(output/'kisan_zindabad_full.ttl'))==2
    config=(output/'repository-config.ttl').read_text()
    assert 'rep:repositoryID "kisan-review"' in config
    assert 'https://w3id.org/kisan-zindabad/' in config
