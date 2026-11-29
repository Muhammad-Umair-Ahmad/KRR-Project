import { useState } from 'react';
import { ArrowDownToLine, ArrowRight, BookOpen, ChevronDown, ExternalLink, GitBranch, Leaf } from 'lucide-react';
import type { Candidate, Decision, FarmContext } from '../lib/types';
import { safeSourceUrl } from '../lib/api';
function Citation({id,onClick}: {id:string;onClick:()=>void}) {return <button className="citation" title={`Read source ${id}`} onClick={onClick}>{id}</button>;}
export default function DecisionMessage({result,onSelect,disabled}: {result:Decision;onSelect:(p:Partial<FarmContext>,q?:string)=>void;disabled:boolean}) {
  const [all,setAll]=useState(false);const [sources,setSources]=useState(false);const [activeSource,setActiveSource]=useState('');
  const sourceId=(id:string)=>`source-${result.turn_id}-${id}`;
  function openSource(id:string){setSources(true);setActiveSource(id);requestAnimationFrame(()=>{const element=document.getElementById(sourceId(id));element?.focus({preventScroll:true});element?.scrollIntoView({block:'nearest',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});});}
  const shown=all?result.candidates:result.candidates.slice(0,5);
  const heading:Record<string,string>={crops:'Here’s what the calendar tells us.',varieties:'Let’s look at the recorded varieties.',diagnose:'Let’s understand what you’re seeing.',management:'Here’s the management evidence.',treatment:'Let’s check the treatment evidence.',fertilizer:'Here’s the fertilizer guidance.',irrigation:'Here’s the irrigation guidance.'};
  function candidate(c:Candidate,i:number){
    return <div className="candidate" key={`${c.name}-${i}`}><div className="candidate-title"><strong>{c.name}</strong>{c.evidence_ids?.map(id=><Citation key={id} id={id} onClick={()=>openSource(id)}/>)}</div><p>{c.reason}</p>
      {result.intent==='diagnose'&&<span className="possibility-label">A possible cause — not a confirmed diagnosis</span>}
      <details className="candidate-reason"><summary>Why this result <ChevronDown size={12}/></summary><span className="rule-id">{c.rule}</span>{c.criteria?.map((criterion,j)=><p key={j}>{criterion.name}: {criterion.state.replaceAll('_',' ')}</p>)}{c.limitations?.map((lim,j)=><p key={j}>{lim}</p>)}</details>
      {['crops','varieties','diagnose'].includes(result.intent)&&<button className="candidate-select" disabled={disabled} onClick={()=>result.intent==='crops'?onSelect({crop:c.name},'Which varieties match my farm?'):result.intent==='varieties'?onSelect({variety:c.name}):onSelect({problem:c.name},'What management information is available?')}>{result.intent==='crops'?'Explore varieties':result.intent==='varieties'?'Choose this variety':'Explore management for this possibility'} <ArrowRight size={13}/></button>}
    </div>;
  }
  function group(label:string,rows:Candidate[]){return rows.length>0&&<details className="result-group"><summary>{label}<span>{rows.length}</span><ChevronDown size={14}/></summary>{rows.map((c,i)=><div className="alternative" key={i}><strong>{c.name}</strong><p>{c.reason}</p>{c.evidence_ids?.map(id=><Citation key={id} id={id} onClick={()=>openSource(id)}/>)}</div>)}</details>;}
  return <article className="assistant-message"><div className="message-avatar"><Leaf size={17}/></div><div className="message-content"><div className="message-byline"><strong>Kisan Assistant</strong><span className={`answer-status status-${result.status}`}>{result.status.replaceAll('_',' ')}</span></div>
    <div className="answer-bubble"><h4>{heading[result.intent]||'Let’s follow the available evidence.'}</h4>
      {!result.candidates.length&&<p>The loaded knowledge doesn’t have enough evidence for a recommendation in this context.</p>}
      <div className="candidate-list">{shown.map(candidate)}</div>
      {result.candidates.length>5&&<button className="show-more" onClick={()=>setAll(!all)}>{all?'Show fewer':`See all ${result.candidates.length} candidates`} <ChevronDown size={14}/></button>}
      {result.follow_up.length>0&&<div className="follow-up"><strong>A little more context?</strong><ul>{[...new Set(result.follow_up)].map((q,i)=><li key={i}>{q}</li>)}</ul></div>}
      {result.gaps.length>0&&<details className="evidence-limits" open={!result.candidates.length}><summary>What the evidence can’t tell us <ChevronDown size={14}/></summary><ul>{result.gaps.map((g,i)=><li key={i}>{g}</li>)}</ul></details>}
      {group('Why alternatives were excluded',result.excluded)}{group('Unknown or unassessed',result.unknown)}{group('Conflicting evidence',result.conflicts)}
      {result.explanation.status!=='not_requested'&&<details className="result-group"><summary>Optional explanation<span>{result.explanation.status.replaceAll('_',' ')}</span></summary><p className="explanation-text">{result.explanation.text}</p><p className="small-print">{result.explanation.validation||result.explanation.detail}</p></details>}
    </div>
    <div className="answer-tools"><button aria-expanded={sources} onClick={()=>setSources(!sources)}><BookOpen size={14}/>{result.evidence.length} source record{result.evidence.length===1?'':'s'}<ChevronDown size={13}/></button><a download href={`/api/session/${encodeURIComponent(result.session_id)}/trace/${result.turn_id}`}><ArrowDownToLine size={14}/> Decision RDF</a></div>
    {sources&&<section className="source-list" aria-label="Source records">{result.evidence.length===0?<p>No matching source records were retrieved.</p>:result.evidence.map(e=><article key={e.id} id={sourceId(e.id)} tabIndex={-1} className={activeSource===e.id?'source-record source-active':'source-record'}><div className="source-heading"><span className="citation-static">{e.id}</span><strong>{e.source}</strong><span>{e.kind}</span></div><p>{e.statement}</p><p className="source-locator">{e.locator}{e.edition?` · ${e.edition}`:''}{e.checked_on?` · checked ${e.checked_on.slice(0,10)}`:''}</p>{safeSourceUrl(e.url)&&<a href={safeSourceUrl(e.url)!} target="_blank" rel="noopener noreferrer">Read original source <ExternalLink size={12}/></a>}</article>)}</section>}
    <details className="reasoning-trace"><summary><GitBranch size={13}/> Follow the reasoning <ChevronDown size={13}/></summary><div className="trace-steps"><span>Farm context</span><ArrowRight size={12}/><span>Graph evidence</span><ArrowRight size={12}/><span>Rules</span><ArrowRight size={12}/><span>Decision</span></div>{result.rules.map(rule=><p key={rule.id}><strong>{rule.id}</strong> {rule.description}</p>)}<details><summary>Context used for this answer</summary><pre>{JSON.stringify(result.context,null,2)}</pre></details>{result.explanation.raw_model_output&&<details><summary>Actual model output for review</summary><pre>{result.explanation.raw_model_output}</pre></details>}</details>
  </div></article>;
}
