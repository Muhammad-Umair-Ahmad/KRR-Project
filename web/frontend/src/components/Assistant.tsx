import { useEffect, useRef, useState } from 'react';
import { ArrowRight, ArrowUpRight, BookOpen, Check, ChevronDown, Leaf, LoaderCircle, MessageCircle, Network, Send, Sprout } from 'lucide-react';
import { useMedia } from '../hooks/useMedia';
import { useAdvisor } from '../hooks/useAdvisor';
import FarmProfile from './FarmProfile';
import ChatGarden from './ChatGarden';
import DecisionMessage from './DecisionMessage';
import type { FarmContext } from '../lib/types';
const prompts=[
  {icon:Sprout,title:'What can I grow?',text:'What can I sow in Punjab on 7 June?'},
  {icon:Leaf,title:'What’s affecting my crop?',text:'My wheat leaves have yellow stripes. Which disease could it be?'},
  {icon:BookOpen,title:'Which seed variety?',text:'Which cotton varieties in Punjab have reported resistance to root rot?'},
];
export default function Assistant() {
  const compact=useMedia('(max-width: 767px)');
  const advisor=useAdvisor();const [question,setQuestion]=useState('');const [explain,setExplain]=useState(false);
  const input=useRef<HTMLTextAreaElement>(null);const transcript=useRef<HTMLDivElement>(null);const previousCount=useRef(0);
  const [selectionNotice,setSelectionNotice]=useState('');
  useEffect(()=>{const listener=(event:Event)=>{const crop=(event as CustomEvent<string>).detail;advisor.update({crop});};window.addEventListener('kisan:crop',listener);return()=>window.removeEventListener('kisan:crop',listener);},[advisor.update]);
  useEffect(()=>{
    const list=transcript.current;
    if(list&&advisor.turns.length>previousCount.current&&previousCount.current>0){
      const latest=list.querySelector<HTMLElement>('.conversation-turn:last-of-type');
      if(latest)list.scrollTop+=latest.getBoundingClientRect().top-list.getBoundingClientRect().top-12;
    }
    previousCount.current=advisor.turns.length;
  },[advisor.turns.length]);
  async function ask(value:string,patch:Partial<FarmContext>={}){setSelectionNotice('');if(await advisor.send(value,explain,patch))setQuestion('');}
  async function select(patch:Partial<FarmContext>,q?:string){if(q)await ask(q,patch);else{advisor.update(patch);setSelectionNotice(`${patch.variety} selected. Save the farm context, or ask your next question to save it automatically.`);input.current?.focus({preventScroll:true});}}
  return <section className="assistant-section" id="assistant" aria-labelledby="assistant-title"><div className="shell">
    <div className="assistant-section-head"><div><div className="chapter-index"><span>YOUR FARMING COMPANION</span><MessageCircle size={18}/></div><h1 id="assistant-title">Kisan Assistant<span className="gold-period">.</span></h1><p>Ask about your crop. Check the sources. Plan your next step.</p></div><ChatGarden busy={advisor.busy}/></div>
    <ol className="chat-quick-guide" aria-label="How to use the assistant"><li><span>1</span> Add farm details <small>optional</small></li><li><span>2</span> Ask your question</li><li><span>3</span> Check the cited sources</li></ol>
    <div className="assistant-layout">
      <FarmProfile context={advisor.context} options={advisor.options} update={advisor.update} save={advisor.save} reset={advisor.reset} disabled={advisor.busy||!advisor.ready} notice={advisor.notice}/>
      <div className="chat-panel"><div className="chat-topbar"><div><span className="assistant-symbol"><Leaf size={21}/></span><div><h2>Your conversation <span lang="ur" dir="rtl">کسان کا ساتھی</span></h2><p><span className={`live-dot ${advisor.ready?'':'dot-pending'}`}/>{advisor.ready?'Ready for your question':'Connecting to your advisor…'}</p></div></div><span className="language-cue">English · Roman Urdu</span></div>
        <div className="chat-transcript" ref={transcript} tabIndex={0} role="region" aria-label="Conversation history">
          {!advisor.turns.length&&<div className="chat-welcome"><span className="welcome-sprout"><Sprout size={34} strokeWidth={1.4}/></span><p className="welcome-eyebrow">ASSALAM-O-ALAIKUM, KISAN BHAI.</p><h3>A good season begins<br/>with a good question.</h3><p>Tell me about your crop and your field.<br/>We’ll look at the evidence together.</p><div className="sample-prompts">{prompts.map(({icon:Icon,title,text})=><button key={title} disabled={advisor.busy||!advisor.ready} onClick={()=>void ask(text)}><Icon size={20}/><span><strong>{title}</strong><small>{text}</small></span><ArrowUpRight size={16}/></button>)}</div><p className="welcome-note"><Check size={13}/> Every returned candidate links to its evidence.</p></div>}
          {advisor.turns.map(turn=><div className="conversation-turn" key={turn.turn_id}><div className="user-message"><span>You</span><p>{turn.question}</p></div><DecisionMessage result={turn.result} onSelect={(patch,q)=>void select(patch,q)} disabled={advisor.busy}/></div>)}
          {advisor.busy&&advisor.pending&&<div className="pending-turn"><div className="user-message"><span>You</span><p>{advisor.pending}</p></div><p className="thinking" role="status"><LoaderCircle className="spin" size={17}/> Checking your context and following the evidence…</p></div>}
        </div>
        <div className="composer-area">
          {selectionNotice&&<p className="selection-notice" role="status">{selectionNotice}</p>}
          {advisor.error&&<div className="connection-error" role="alert"><p>{advisor.error}</p>{!advisor.ready&&<button onClick={()=>window.location.reload()}>Reconnect <ArrowRight size={13}/></button>}</div>}
          <p id="question-help" className="question-help">{compact?'Write your question, then tap Send.':'Enter to send · Shift + Enter for a new line'}</p><form className="composer" aria-busy={advisor.busy} onSubmit={e=>{e.preventDefault();void ask(question);}}><label className="sr-only" htmlFor="question">Ask the Kisan Assistant</label><textarea ref={input} id="question" aria-describedby="question-help" rows={2} value={question} onChange={e=>setQuestion(e.target.value)} maxLength={4000} placeholder="What’s on your mind, Kisan bhai?" disabled={advisor.busy||!advisor.ready} onKeyDown={e=>{if(!compact&&e.key==='Enter'&&!e.shiftKey&&!e.nativeEvent.isComposing){e.preventDefault();void ask(question);}}}/><button className="send-button" type="submit" disabled={!question.trim()||advisor.busy||!advisor.ready} aria-label="Send your question">{advisor.busy?<LoaderCircle className="spin" size={20}/>:<Send size={20}/>}</button></form>
          <p className="sr-only" role="status">{advisor.busy?'Looking for source-backed guidance.':advisor.turns.length?'Answer ready. Review the result and its sources above.':''}</p><div className="composer-bottom"><label className="checkbox-label"><input type="checkbox" checked={explain} disabled={advisor.busy} onChange={e=>setExplain(e.target.checked)}/> Add an AI explanation</label><span><BookOpen size={12}/> Evidence first. Always.</span></div>
          <details className="assistant-scope"><summary>What can this assistant help with? <ChevronDown size={12}/></summary><p>Wheat, rice and cotton in Punjab and Sindh. Source-listed calendars, varieties, possible symptom causes and scoped management guidance. Source coverage is limited. Current product labels are required for spray advice; none are loaded. Optional AI wording is conservatively checked against cited evidence.</p><p>For other crops, the original competency questions and model comparisons, visit the <a href="/explorer#ask">graph explorer <ArrowUpRight size={12}/></a>.</p></details>
        </div>
      </div>
    </div>
    <div className="research-strip"><span className="research-icon"><Network size={22}/></span><p><strong>Curious about the science?</strong> See the knowledge graph, reasoning rules and model comparisons behind the conversation.</p><a className="text-link" href="/explorer#graph">Step inside the research lab <ArrowUpRight size={15}/></a></div>
  </div></section>;
}
