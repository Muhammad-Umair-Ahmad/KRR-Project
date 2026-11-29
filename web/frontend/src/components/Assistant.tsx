import { useEffect, useRef, useState } from 'react';
import { ArrowRight, ArrowUpRight, BookOpen, Camera, Check, ChevronDown, Leaf, LoaderCircle, MessageCircle, MapPin, X, Send, Sprout } from 'lucide-react';
import { useMedia } from '../hooks/useMedia';
import { useAdvisor } from '../hooks/useAdvisor';
import FarmProfile from './FarmProfile';
import CropDoctorTools from './CropDoctorTools';
import ChatGarden from './ChatGarden';
import DecisionMessage from './DecisionMessage';
import type { FarmContext } from '../lib/types';
const prompts=[
  {icon:Sprout,title:'What can I grow?',text:'What can I sow in Punjab on 7 June?'},
  {icon:Leaf,title:'What’s affecting my crop?',text:'My wheat leaves have yellow stripes. Which disease could it be?'},
  {icon:BookOpen,title:'Ask a farming question',text:'Which cotton varieties in Punjab have reported resistance to root rot?'},
];
export default function Assistant() {
  const compact=useMedia('(max-width: 767px)');
  const advisor=useAdvisor();const [question,setQuestion]=useState('');const [explain,setExplain]=useState(true);
  const input=useRef<HTMLTextAreaElement>(null);const transcript=useRef<HTMLDivElement>(null);const previousCount=useRef(0);
  const [selectionNotice,setSelectionNotice]=useState('');const [detailsOpen,setDetailsOpen]=useState(false);const farmPanel=useRef<HTMLDivElement>(null);
  useEffect(()=>{if(detailsOpen)farmPanel.current?.focus({preventScroll:true});},[detailsOpen]);
  useEffect(()=>{const listener=(event:Event)=>{const crop=(event as CustomEvent<string>).detail;advisor.update({crop});};window.addEventListener('kisan:crop',listener);return()=>window.removeEventListener('kisan:crop',listener);},[advisor.update]);
  useEffect(()=>{
    const list=transcript.current;
    if(list&&advisor.turns.length>previousCount.current&&previousCount.current>0){
      const latest=list.querySelector<HTMLElement>('.conversation-turn:last-of-type');
      if(latest)list.scrollTop+=latest.getBoundingClientRect().top-list.getBoundingClientRect().top-12;
    }
    previousCount.current=advisor.turns.length;
  },[advisor.turns.length]);
  const farmSummary=[advisor.context.crop,advisor.context.district||advisor.context.zone||advisor.context.province].filter(Boolean).join(' · ');
  async function ask(value:string,patch:Partial<FarmContext>={}){setSelectionNotice('');if(await advisor.send(value,explain,patch))setQuestion('');}
  async function select(patch:Partial<FarmContext>,q?:string){if(q)await ask(q,patch);else{advisor.update(patch);setSelectionNotice(`${patch.variety} selected. Save the farm context, or ask your next question to save it automatically.`);input.current?.focus({preventScroll:true});}}
  return <section className="assistant-section fullscreen-assistant" id="assistant" aria-labelledby="assistant-title"><div className="chat-content-shell">
    <div className="assistant-section-head"><div><div className="chapter-index"><span>YOUR FARMING COMPANION</span><MessageCircle size={18}/></div><h1 id="assistant-title">Kisan Assistant<span className="gold-period">.</span></h1><p title={farmSummary||undefined}>{farmSummary?'Your farm: '+farmSummary:'Source-backed guidance for your field.'}</p></div><div className="workspace-header-actions"><button className="farm-details-toggle" aria-expanded={detailsOpen} aria-controls="workspace-farm-details" onClick={()=>setDetailsOpen(!detailsOpen)}>{detailsOpen?<X size={17}/>:<MapPin size={17}/>}<span>{detailsOpen?(compact?'Back to chat':'Close farm details'):'Farm details'}</span></button><ChatGarden busy={advisor.busy}/></div></div>
    <div className={`assistant-layout ${detailsOpen?'farm-details-open':''}`}>
      <div ref={farmPanel} className="workspace-farm-panel" id="workspace-farm-details" role="region" aria-label="Farm details panel" tabIndex={-1} hidden={!detailsOpen}><FarmProfile expanded={detailsOpen} context={advisor.context} options={advisor.options} update={advisor.update} save={advisor.save} reset={advisor.reset} disabled={advisor.busy||!advisor.ready} notice={advisor.notice}/></div>
      <div className="chat-panel" hidden={compact&&detailsOpen}><div className="chat-topbar"><div><span className="assistant-symbol"><Leaf size={21}/></span><div><h2>Your conversation <span lang="ur" dir="rtl">کسان کا ساتھی</span></h2><p><span className={`live-dot ${advisor.ready?'':'dot-pending'}`}/>{advisor.ready?'Ready for your question':'Connecting to your advisor…'}</p></div></div><label className="language-picker">Reply language<select aria-label="Reply language" value={advisor.context.language||'en'} disabled={advisor.busy} onChange={e=>advisor.update({language:e.target.value as FarmContext['language']})}><option value="en">English</option><option value="ur-Latn">Roman Urdu</option><option value="ur">اردو</option></select></label></div>
        <div className="chat-transcript" ref={transcript} tabIndex={0} role="region" aria-label="Conversation history">
          <CropDoctorTools context={advisor.context} options={advisor.options} busy={advisor.busy||!advisor.ready} update={advisor.update} cases={advisor.cases} changeCase={advisor.changeCase} image={advisor.image} upload={file=>advisor.uploadImage(file,explain)} remove={advisor.removeImage}/>
          {!advisor.turns.length&&<div className="chat-welcome"><span className="welcome-sprout"><Sprout size={34} strokeWidth={1.4}/></span><p className="welcome-eyebrow">ASSALAM-O-ALAIKUM, KISAN BHAI.</p><h3>A good season begins<br/>with a good question.</h3><p>Tell me about your crop and your field.<br/>Use Farm details to add context, then ask below.</p><div className="sample-prompts">{prompts.map(({icon:Icon,title,text})=><button key={title} disabled={advisor.busy||!advisor.ready} onClick={()=>void ask(text)}><Icon size={20}/><span><strong>{title}</strong><small>{text}</small></span><ArrowUpRight size={16}/></button>)}</div><p className="welcome-note"><Check size={13}/> Every returned candidate links to its evidence.</p></div>}
          {advisor.turns.map((turn,index)=><div className="conversation-turn" key={turn.turn_id}><div className="user-message"><span>You{turn.result.context.crop?` · ${turn.result.context.crop}`:''}{turn.result.context.field_name?` · ${turn.result.context.field_name}`:''}</span><p>{turn.question}</p></div><DecisionMessage result={turn.result} onSelect={(patch,q)=>void select(patch,q)} disabled={advisor.busy||index!==advisor.turns.length-1||!!(turn.result.context.case_id&&turn.result.context.case_id!==advisor.context.case_id)}/></div>)}
          {advisor.busy&&advisor.pending&&<div className="pending-turn"><div className="user-message"><span>You</span><p>{advisor.pending}</p></div><p className="thinking" role="status"><LoaderCircle className="spin" size={17}/> Checking your context and following the evidence…</p></div>}
        </div>
        <div className="composer-area">
          <button className="photo-entry" disabled={advisor.busy||!advisor.ready} onClick={()=>{const tools=document.getElementById('crop-photo-tools') as HTMLDetailsElement|null;if(tools){tools.open=true;tools.scrollIntoView({block:'start',behavior:'smooth'});tools.querySelector('select')?.focus({preventScroll:true});}}}><Camera size={16}/> Check a leaf photo <span>Tomato · Potato</span></button>
          {selectionNotice&&<p className="selection-notice" role="status">{selectionNotice}</p>}
          {advisor.error&&<div className="connection-error" role="alert"><p>{advisor.error}</p>{!advisor.ready&&<button onClick={()=>window.location.reload()}>Reconnect <ArrowRight size={13}/></button>}</div>}
          <p id="question-help" className="question-help">{compact?'Write your question, then tap Send.':'Enter to send · Shift + Enter for a new line'}</p><form className="composer" aria-busy={advisor.busy} onSubmit={e=>{e.preventDefault();void ask(question);}}><label className="sr-only" htmlFor="question">Ask the Kisan Assistant</label><textarea ref={input} id="question" aria-describedby="question-help" rows={2} value={question} onChange={e=>setQuestion(e.target.value)} maxLength={4000} placeholder="What’s on your mind, Kisan bhai?" disabled={advisor.busy||!advisor.ready} onKeyDown={e=>{if(!compact&&e.key==='Enter'&&!e.shiftKey&&!e.nativeEvent.isComposing){e.preventDefault();void ask(question);}}}/><button className="send-button" type="submit" disabled={!question.trim()||advisor.busy||!advisor.ready} aria-label="Send your question">{advisor.busy?<LoaderCircle className="spin" size={20}/>:<Send size={20}/>}</button></form>
          <p className="sr-only" role="status">{advisor.busy?'Looking for source-backed guidance.':advisor.turns.length?'Answer ready. Review the result and its sources above.':''}</p><div className="composer-bottom"><label className="checkbox-label"><input type="checkbox" checked={explain} disabled={advisor.busy} onChange={e=>setExplain(e.target.checked)}/> Use AI answers</label><span><BookOpen size={12}/> Graph evidence + general guidance.</span></div>
          <details className="assistant-scope"><summary>What can this assistant help with? <ChevronDown size={12}/></summary><p>Planning and variety decisions: wheat, rice and cotton in Punjab and Sindh. Health investigations: those crops plus tomato and potato. English, Roman Urdu and Urdu inputs; translated guidance summaries with original source text retained. Optional tomato/potato photos contribute unverified predictions, separately from graph evidence. Source coverage is limited. Current product labels are required for spray advice; none are loaded. AI answers use graph evidence where available and can add clearly labelled general guidance. Model-generated advice is not verified by the graph.</p><p>For other crops, the original competency questions and model comparisons, visit the <a href="/explorer#ask">graph explorer <ArrowUpRight size={12}/></a>.</p></details>
        </div>
      </div>
    </div>
  </div></section>;
}
