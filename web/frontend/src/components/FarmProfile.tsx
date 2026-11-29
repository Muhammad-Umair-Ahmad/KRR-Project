import { useState } from 'react';
import { MapPin, ChevronDown, Check, RotateCcw, SlidersHorizontal } from 'lucide-react';
import type { FarmContext, Options } from '../lib/types';
import { CropIcon } from './CropIcon';
import { useMedia } from '../hooks/useMedia';
export default function FarmProfile({context,options,update,save,reset,disabled,notice,expanded=false}: {expanded?:boolean;context:FarmContext;options:Options|null;update:(p:Partial<FarmContext>)=>void;save:()=>Promise<boolean>;reset:()=>Promise<void>;disabled:boolean;notice:string}) {
  const [confirmClear,setConfirmClear]=useState(false);
  const compact=useMedia('(max-width: 767px)');
  return <aside className="farm-panel" aria-label="Farm details"><details className="farm-details" open={expanded||!compact}><summary><span className="farm-panel-heading"><span className="icon-tile"><MapPin size={19}/></span><span>Your farm details<small>Help us match guidance to your field.</small></span></span><ChevronDown size={17}/></summary>
    <form onSubmit={e=>{e.preventDefault();void save();}}><fieldset disabled={disabled}>
      <label>Field / plot name<input value={context.field_name||''} maxLength={120} placeholder="e.g. North field" onChange={e=>update({field_name:e.target.value})}/></label>
      <p className="privacy-copy">Changing the crop or field starts a separate investigation. Saved cases can be resumed under Crop check.</p>
      <label>Province<select value={context.province} onChange={e=>update({province:e.target.value})}><option value="">Choose your province</option>{(options?.core_provinces||['Punjab','Sindh']).map(p=><option key={p}>{p}</option>)}</select></label>
      <label>Planning date<input aria-label="Planning date" type="date" value={context.date} onChange={e=>update({date:e.target.value})}/></label>
      <div className="field-label">Your crop</div><div className="crop-picker" role="group" aria-label="Choose your crop">{(options?.health_crops||['Wheat','Cotton','Rice','Tomato','Potato']).map(crop=><button key={crop} type="button" aria-pressed={context.crop===crop} onClick={()=>update({crop:context.crop===crop?'':crop})}><CropIcon crop={crop}/><span>{crop}</span></button>)}</div>
      <label>Water supply<select value={context.irrigation} onChange={e=>update({irrigation:e.target.value})}><option value="unknown">Not sure yet</option><option value="irrigated">Irrigated</option><option value="rainfed">Rainfed / barani</option></select></label>
      <details className="advanced-context"><summary><SlidersHorizontal size={14}/> Crop health & more <ChevronDown size={14}/></summary>
        <label>Calendar zone<select value={context.zone} onChange={e=>update({zone:e.target.value,district:''})}><option value="">All zones in province</option>{options?.zones.filter(z=>!context.province||z.provinces.includes(context.province)).map(z=><option key={z.name}>{z.name}</option>)}</select></label>
        <label>District / city<input value={context.district} maxLength={120} placeholder="e.g. Faisalabad" onChange={e=>update({district:e.target.value})}/></label>
        <label>Seed variety<input value={context.variety} maxLength={120} placeholder="If you know it" onChange={e=>update({variety:e.target.value})}/></label>
        <label>Growth stage<select value={context.stage} onChange={e=>update({stage:e.target.value})}><option value="">Not specified</option>{['sowing','nursery','seedling','tillering','vegetative','booting','heading','flowering','fruiting','ripening','harvest'].map(s=><option key={s} value={s}>{s[0].toUpperCase()+s.slice(1)}</option>)}</select></label>
        <label>Affected plant part<select value={context.plant_part} onChange={e=>update({plant_part:e.target.value})}><option value="">Not specified</option>{['leaf','stem','root','panicle','boll','plant','fruit','tuber'].map(p=><option key={p} value={p}>{p}</option>)}</select></label>
        <label>Observed symptoms<textarea rows={2} key={context.symptoms.join('|')} defaultValue={context.symptoms.join(', ')} maxLength={1000} placeholder="Separate observations with commas" onBlur={e=>update({symptoms:e.target.value.split(',').map(s=>s.trim()).filter(Boolean)})}/></label>
        <label>Symptoms explicitly absent<input value={(context.absent_symptoms||[]).join(', ')} placeholder="Separate with commas" onChange={e=>update({absent_symptoms:e.target.value.split(',').map(s=>s.trim()).filter(Boolean)})}/></label>
        <label>Crop age<input value={context.crop_age||''} maxLength={120} placeholder="e.g. 30 days" onChange={e=>update({crop_age:e.target.value})}/></label>
        <label>First noticed<input value={context.onset||''} maxLength={120} placeholder="e.g. three days ago" onChange={e=>update({onset:e.target.value})}/></label>
        <label>Spread<select value={context.spread||'unknown'} onChange={e=>update({spread:e.target.value})}>{['unknown','one_plant','scattered','widespread','rapid'].map(s=><option key={s} value={s}>{s.replaceAll('_',' ')}</option>)}</select></label>
        <label>Severity<select value={context.severity||'unknown'} onChange={e=>update({severity:e.target.value})}>{['unknown','mild','moderate','severe'].map(s=><option key={s}>{s}</option>)}</select></label>
        <label>Problem being investigated<input value={context.problem} maxLength={120} placeholder="A possibility, not a diagnosis" onChange={e=>update({problem:e.target.value})}/></label>
        <label>Desired resistance<input value={context.resistance_target} maxLength={120} placeholder="e.g. yellow rust" onChange={e=>update({resistance_target:e.target.value})}/></label>
        <label>Seed-rate units<select value={context.units} onChange={e=>update({units:e.target.value})}><option value="source">Original source units</option><option value="acre">Also show kg/acre</option></select></label>
        <label className="checkbox-label"><input type="checkbox" checked={context.soil_test} onChange={e=>update({soil_test:e.target.checked})}/> I have a soil-test report</label>
      </details>
      <button className="button button-save" type="submit"><Check size={16}/> Save farm details</button>
    </fieldset></form>
    <p className="save-notice" role="status">{notice||'Your details are saved when you ask, or when you choose Save farm details.'}</p>
    {confirmClear?<div className="clear-confirmation" role="group" aria-label="Confirm clearing your conversation"><p>Clear this conversation and its farm details? This cannot be undone.</p><div><button className="keep-conversation" autoFocus disabled={disabled} onClick={()=>setConfirmClear(false)}>Keep conversation</button><button className="confirm-clear" disabled={disabled} onClick={async()=>{await reset();setConfirmClear(false);}}>Clear everything</button></div></div>:<button className="reset-button" disabled={disabled} onClick={()=>setConfirmClear(true)}><RotateCcw size={13}/> Clear conversation & farm details</button>}
    <p className="privacy-copy">Saved on this app’s local server. Your observations stay separate from source facts. Reset removes this session.</p>
  </details></aside>;
}
