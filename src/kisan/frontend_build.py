"""Ensure the CLI serves the React sources in the current checkout, after pulls or branch switches."""
import hashlib,json,shutil,subprocess
from pathlib import Path
from kisan.common import ROOT

def source_digest(root=ROOT):
 frontend=root/'web/frontend'
 paths=[p for directory in ['src','public'] for p in (frontend/directory).rglob('*') if p.is_file()]
 paths += [frontend/name for name in ['package.json','package-lock.json','index.html','vite.config.ts','tsconfig.json']]
 digest=hashlib.sha256()
 for path in sorted(p for p in paths if p.exists()):
  digest.update(path.relative_to(frontend).as_posix().encode());digest.update(b'\0');digest.update(path.read_bytes());digest.update(b'\0')
 return digest.hexdigest()

def ensure_frontend(root=ROOT):
 frontend=root/'web/frontend';output=root/'web/dist/index.html';stamp=root/'.runtime/frontend-build.json'
 current=source_digest(root)
 try:previous=json.loads(stamp.read_text()).get('source_sha256')
 except (OSError,ValueError):previous=None
 if output.is_file() and previous==current:return False
 npm=shutil.which('npm')
 if not npm:raise RuntimeError('Install Node.js 22.12+ and npm, then run npm --prefix web/frontend ci.')
 if not (frontend/'node_modules').is_dir():raise RuntimeError('Frontend dependencies are missing. Run npm --prefix web/frontend ci, then start the server again.')
 print('Building the current React frontend before starting the website ...',flush=True)
 subprocess.run([npm,'--prefix',str(frontend),'run','build'],cwd=root,check=True)
 if not output.is_file():raise RuntimeError('Frontend build did not create web/dist/index.html.')
 stamp.parent.mkdir(parents=True,exist_ok=True);stamp.write_text(json.dumps({'source_sha256':current})+'\n')
 return True
