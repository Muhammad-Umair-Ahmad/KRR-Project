"""Checkout/build compatibility, including optional image dependencies."""
import builtins,importlib.util,json
from pathlib import Path
import pytest
from kisan.frontend_build import source_digest,ensure_frontend

def checkout(tmp_path):
 frontend=tmp_path/'web/frontend';(frontend/'src').mkdir(parents=True);(frontend/'src/main.tsx').write_text('current source')
 for name in ['package.json','package-lock.json','index.html','vite.config.ts','tsconfig.json']:(frontend/name).write_text('{}')
 return frontend

def test_branch_change_invalidates_frontend_build(tmp_path,monkeypatch):
 frontend=checkout(tmp_path);(frontend/'node_modules').mkdir();(tmp_path/'web/dist').mkdir();(tmp_path/'web/dist/index.html').write_text('compiled')
 (tmp_path/'.runtime').mkdir();(tmp_path/'.runtime/frontend-build.json').write_text(json.dumps({'source_sha256':source_digest(tmp_path)}))
 assert ensure_frontend(tmp_path) is False
 (frontend/'src/main.tsx').write_text('new branch source')
 calls=[];monkeypatch.setattr('kisan.frontend_build.shutil.which',lambda _: '/test/npm');monkeypatch.setattr('kisan.frontend_build.subprocess.run',lambda *a,**k:calls.append((a,k)))
 assert ensure_frontend(tmp_path) is True and len(calls)==1
 assert json.loads((tmp_path/'.runtime/frontend-build.json').read_text())['source_sha256']==source_digest(tmp_path)

def test_missing_frontend_dependencies_have_actionable_error(tmp_path,monkeypatch):
 checkout(tmp_path);monkeypatch.setattr('kisan.frontend_build.shutil.which',lambda _: '/test/npm')
 with pytest.raises(RuntimeError,match='npm --prefix web/frontend ci'):ensure_frontend(tmp_path)

def test_image_metadata_does_not_require_pillow_or_onnx_import(monkeypatch):
 original=builtins.__import__
 def limited(name,*a,**k):
  if name.split('.')[0] in {'PIL','onnxruntime','numpy'}:raise ImportError('Optional runtime unavailable')
  return original(name,*a,**k)
 path=Path('src/kisan/advisory/images.py');spec=importlib.util.spec_from_file_location('isolated_optional_images',path);module=importlib.util.module_from_spec(spec)
 monkeypatch.setattr(builtins,'__import__',limited);spec.loader.exec_module(module)
 assert 'ready' in module.availability()
