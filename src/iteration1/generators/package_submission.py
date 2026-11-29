"""Package only reviewable project deliverables, never runtime data or licences."""
import hashlib
from pathlib import Path
import zipfile

root=Path(__file__).resolve().parents[1]
output=root/'dist/AI3001_Iteration1_Kisan_Zindabad.zip'
output.parent.mkdir(exist_ok=True)
folders=['Data','Dataset','GraphDB','Ontology','RDF_Knowledge_Graph','SPARQL_Queries','Results','Visualization','Report','kisan','scripts','tests']
files=[root/'README.md',root/'requirements.txt',root/'requirements-report.txt',root/'.gitignore']
for folder in folders:
    files.extend(p for p in (root/folder).rglob('*') if p.is_file()
                 and '__pycache__' not in p.parts and p.suffix not in ['.pyc','.log']
                 and p.name!='.DS_Store' and 'license' not in p.name.casefold())
files=sorted(set(files))
manifest='\n'.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(p.relative_to(root)) for p in files)+'\n'
with zipfile.ZipFile(output,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for p in files:z.write(p,p.relative_to(root))
    z.writestr('MANIFEST_SHA256.txt',manifest)
with zipfile.ZipFile(output) as z:
    bad=z.testzip()
    if bad:raise RuntimeError('ZIP integrity failure: '+bad)
print(f'{output}\n{len(files)} files; {output.stat().st_size:,} bytes; ZIP integrity checked.')
