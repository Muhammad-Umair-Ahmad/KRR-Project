import {useEffect,useRef,useState} from 'react';
import type {FarmContext,ImageAssessment,Options} from '../lib/types';
export default function CropDoctorTools({context,options,image,busy,update,upload,remove,cases=[],changeCase}:{cases?:FarmContext[];changeCase?:(id?:string)=>Promise<void>;context:FarmContext;options:Options|null;image?:ImageAssessment|null;busy:boolean;update:(p:Partial<FarmContext>)=>void;upload:(f:File)=>Promise<void>;remove:()=>Promise<void>}){
 const [file,setFile]=useState<File|null>(null),[preview,setPreview]=useState(''),[error,setError]=useState('');const input=useRef<HTMLInputElement>(null);
 useEffect(()=>{if(!file){setPreview('');return;}const url=URL.createObjectURL(file);setPreview(url);return()=>URL.revokeObjectURL(url);},[file]);
 useEffect(()=>{setFile(null);setError('');if(input.current)input.current.value='';},[context.crop,context.field_name,context.case_id]);
 const photoCrop=['Tomato','Potato'].includes(context.crop);
 return <details className="doctor-tools" id="crop-photo-tools"><summary>Crop check · observations & optional photo</summary><div className="doctor-tools-body">
 <div className="case-controls"><button disabled={busy} onClick={()=>void changeCase?.()}>Start a new investigation</button>{cases.length>1&&<label>Resume a saved investigation<select value={context.case_id||''} disabled={busy} onChange={e=>void changeCase?.(e.target.value)}>{cases.map(c=><option key={c.case_id} value={c.case_id}>{c.field_name||'Unnamed field'} · {c.crop||'Crop not selected'} · {c.case_id?.slice(0,6)}</option>)}</select></label>}</div>
 <p>Planning: wheat, rice and cotton. Health investigations also include tomato and potato.</p>
 <label>Crop being checked<select disabled={busy} value={context.crop} onChange={e=>update({crop:e.target.value})}><option value="">Choose crop</option>{(options?.health_crops||['Wheat','Rice','Cotton','Tomato','Potato']).map(c=><option key={c}>{c}</option>)}</select></label>
 <div className="observation-summary" aria-label="What you told us"><strong>What you told us</strong><p>{context.crop||'Crop not selected'}{context.field_name?` · ${context.field_name}`:''}</p><p>Present: {context.symptoms.join(', ')||'Not recorded'}</p><p>Absent: {context.absent_symptoms?.join(', ')||'Not recorded'}</p><p>Not sure: {context.uncertain_symptoms?.join(', ')||'Not recorded'}</p><small>Correct these in Farm details or describe the change in chat.</small></div>
 <p><strong>Check a leaf photo</strong> · tomato and potato only. Select the crop, choose a clear close-up, then select Check this photo. The result will appear in your conversation with the next questions. Photos are processed locally; only predictions and a digest are saved.</p>
 {!photoCrop?<p>Select tomato or potato to add a photo. Text investigation works without one.</p>:<>
 <label className="photo-input">Choose or retake a leaf photo<input ref={input} type="file" accept="image/jpeg,image/png,image/webp" disabled={busy||!options?.image_assistance?.ready} onChange={e=>{const f=e.target.files?.[0];setError('');if(f&&f.size>6*1024*1024){setError('Choose a photo smaller than 6 MB.');setFile(null);}else setFile(f||null);}}/></label>
 {!options?.image_assistance?.ready&&<p>Photo model is unavailable. You can continue using text.</p>}
 {preview&&<div className="photo-preview"><img src={preview} alt="Your selected crop leaf"/><button disabled={busy} onClick={()=>{setFile(null);if(input.current)input.current.value='';}}>Remove selected photo</button></div>}
 {file&&<button className="doctor-action" disabled={busy} onClick={()=>void upload(file)}>Check this photo</button>}
 </>}
 {error&&<p role="alert">{error}</p>}
 {image&&<div className="image-result" role="status"><strong>{image.label}</strong><p>{image.status.replaceAll('_',' ')} · model score {(image.score*100).toFixed(1)}% (not diagnostic certainty)</p><p>{image.message}</p><p>The conversation compares this prediction with graph evidence and asks about visible symptoms.</p><button disabled={busy} onClick={()=>void remove()}>Remove saved photo prediction</button></div>}
 </div></details>;
}
