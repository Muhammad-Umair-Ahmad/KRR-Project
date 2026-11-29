"""Export one self-contained Turtle graph and an OWL2-RL GraphDB repository config."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from rdflib import Graph
from rdflib.compare import isomorphic

ROOT = Path(__file__).resolve().parents[1]


def export(output: Path, repository: str):
    import re
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', repository):
        raise ValueError('Repository ID must contain letters, numbers, hyphens or underscores.')
    sources = [ROOT / 'ontology/kisan_zindabad.ttl', ROOT / 'rdf/instances.ttl']
    graph = Graph()
    for source in sources:
        graph.parse(source, format='turtle')
    output.mkdir(parents=True, exist_ok=True)
    target = output / 'kisan_zindabad_full.ttl'
    graph.serialize(destination=target, format='turtle', encoding='utf-8')
    loaded = Graph().parse(target, format='turtle')
    if len(loaded) != len(graph) or not isomorphic(graph, loaded):
        raise AssertionError('Export did not round-trip as the complete source graph.')
    config = (ROOT / 'config/graphdb.ttl').read_text().replace('rep:repositoryID "kisan-zindabad"', f'rep:repositoryID "{repository}"')
    (output / 'repository-config.ttl').write_text(config)
    manifest = {
        'rdf_file': target.name, 'format': 'text/turtle', 'repository': repository,
        'explicit_triples': len(graph), 'ruleset': 'owl2-rl', 'round_trip_verified': True,
        'inferred_file_included': False,
        'sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
        'sources': [{'path': str(p.relative_to(ROOT)), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in sources],
    }
    (output / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps({'file': str(target), **manifest}, indent=2), flush=True)
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'exports/graphdb')
    parser.add_argument('--repo', default='kisan-zindabad')
    args = parser.parse_args()
    export(args.output, args.repo)
