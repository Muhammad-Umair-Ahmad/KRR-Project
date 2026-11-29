"""Verify checked-in text snapshot hashes without network or trust promotion."""
import hashlib
import json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
data=json.loads((root/'data/curated/advisory_claims.json').read_text())
rows=[]
for source in data['sources']:
    snapshot=source.get('snapshot')
    row={'id':source['id'],'url':source['url'],'snapshot':snapshot,'status':'no_local_snapshot'}
    if snapshot:
        path=root/snapshot
        digest=hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None
        row.update(actual_sha256=digest,status='verified_hash' if digest==source['sha256'] else 'mismatch')
    rows.append(row)
report={'checked_on':data['checked_on'],'sources':rows,'note':'A matching hash proves local snapshot integrity, not agronomic truth or currentness. Sources without snapshots retain their explicit access limitations.'}
path=root/'results/audit/advisory_sources.json';path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
if any(r['status']=='mismatch' for r in rows):raise SystemExit(1)
