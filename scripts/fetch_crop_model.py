"""Download the pinned public ONNX weights without executing third-party code."""
import hashlib,json,urllib.request
from pathlib import Path
root=Path(__file__).resolve().parents[1]/'models/crop-doctor'
manifest=json.loads((root/'manifest.json').read_text())
url=f'https://huggingface.co/{manifest["repository"]}/resolve/{manifest["revision"]}/model.onnx'
with urllib.request.urlopen(url,timeout=60) as response:content=response.read(25*1024*1024)
if hashlib.sha256(content).hexdigest()!=manifest['sha256']:raise SystemExit('Checksum mismatch; weights were not installed.')
(root/'model.onnx').write_bytes(content)
print('Installed pinned CPU crop-image model. Field validation is pending.')
