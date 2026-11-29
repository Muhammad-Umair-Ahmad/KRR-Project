"""Local CPU image predictions. No remote upload, no prediction-to-disease assertion."""
from functools import lru_cache
from io import BytesIO
import hashlib,json,warnings
from importlib.util import find_spec
from kisan.common import ROOT
MODEL_DIR=ROOT/'models/crop-doctor'
MAX_BYTES=6*1024*1024
MAPPING={'Early blight':'early blight','Late blight':'late blight','Bacterial spot':'bacterial spot','Spider mites Two spotted spider mite':'spider mites','Tomato YellowLeaf Curl Virus':'tomato yellow leaf curl'}

def availability():
 ready=all(find_spec(module) is not None for module in ['onnxruntime','PIL','numpy']) and all((MODEL_DIR/name).is_file() for name in ['model.onnx','config.json','manifest.json'])
 return {'ready':ready,'crops':['Tomato','Potato'],'experimental':True,'message':'Optional single-leaf photo assistance. Field accuracy has not been validated. A model score is not a diagnosis probability.'}

@lru_cache(maxsize=1)
def model():
 import onnxruntime as ort
 config=json.loads((MODEL_DIR/'config.json').read_text());manifest=json.loads((MODEL_DIR/'manifest.json').read_text())
 if hashlib.sha256((MODEL_DIR/'model.onnx').read_bytes()).hexdigest()!=manifest['sha256']:raise RuntimeError('Image model checksum mismatch')
 ort.disable_telemetry_events()
 options=ort.SessionOptions();options.intra_op_num_threads=2;options.inter_op_num_threads=1
 return ort.InferenceSession(str(MODEL_DIR/'model.onnx'),sess_options=options,providers=['CPUExecutionProvider']),config,manifest

def predict(content,crop):
 import numpy as np
 from PIL import Image,ImageOps,UnidentifiedImageError
 if crop not in {'Tomato','Potato'}:raise ValueError('Photo assistance supports tomato and potato only. Select the crop first.')
 if not content or len(content)>MAX_BYTES:raise ValueError('Choose an image smaller than 6 MB.')
 try:
  with warnings.catch_warnings():
   warnings.simplefilter('error',Image.DecompressionBombWarning)
   with Image.open(BytesIO(content)) as original:
    if original.format not in {'JPEG','PNG','WEBP'}:raise ValueError('Use a JPEG, PNG or WebP photo.')
    if original.width*original.height>16_000_000:raise ValueError('Choose a photo below 16 megapixels.')
    if min(original.size)<96:raise ValueError('The photo is too small; use a clearer close-up.')
    im=ImageOps.exif_transpose(original).convert('RGBA');bg=Image.new('RGBA',im.size,'white');im=Image.alpha_composite(bg,im).convert('RGB')
 except (UnidentifiedImageError,OSError,Image.DecompressionBombError,Image.DecompressionBombWarning) as e:raise ValueError('The file could not be read as a supported image.') from e
 session,cfg,manifest=model();p=cfg['preprocessing'];w,h=im.size;size=p['resize_size'];im=im.resize((int(w*size/min(w,h)),int(h*size/min(w,h))),Image.Resampling.BILINEAR)
 size=p['crop_size'];x=(im.width-size)//2;y=(im.height-size)//2;im=im.crop((x,y,x+size,y+size));arr=np.asarray(im,dtype=np.float32)/255
 tensor=((arr-np.array(p['mean'],dtype=np.float32))/np.array(p['std'],dtype=np.float32)).transpose(2,0,1)[None]
 logits=session.run(None,{session.get_inputs()[0].name:tensor.astype(np.float32)})[0][0]/cfg['temperature'];prob=np.exp(logits-logits.max());prob/=prob.sum()
 ranked=np.argsort(prob)[::-1][:3];top=cfg['classes'][int(ranked[0])];score=float(prob[ranked[0]])
 status='candidate' if score>=cfg['confidence_threshold'] and top['crop']==crop and top['condition'] in MAPPING else 'uncertain'
 if top['crop']!=crop:status='crop_mismatch'
 elif top['is_healthy']:status='no_supported_disease_label'
 elif top['condition'] not in MAPPING:status='unsupported_label'
 return {'status':status,'crop':top['crop'],'selected_crop':crop,'problem':MAPPING.get(top['condition']),'label':top['display_name'],'score':score,'threshold':cfg['confidence_threshold'],'revision':manifest['revision'],'model':cfg['model_name'],'image_sha256':hashlib.sha256(content).hexdigest(),'top_predictions':[{'label':cfg['classes'][int(i)]['display_name'],'score':float(prob[i])} for i in ranked],
  'message':'Experimental image suggestion. Healthy-looking and high-scoring images do not establish crop health. Continue with reported observations; field validation is pending.'}
