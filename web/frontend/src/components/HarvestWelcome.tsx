import { Component, lazy, Suspense, useEffect, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import { ArrowDown, ArrowRight, ArrowUpRight, ChevronLeft, ChevronRight, RotateCcw } from 'lucide-react';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { useMedia } from '../hooks/useMedia';
import { PHASES, growthAt } from '../lib/growthTimeline';
import type { DioramaState } from './diorama/HarvestScene';
const HarvestScene=lazy(()=>import('./diorama/HarvestScene'));
gsap.registerPlugin(ScrollTrigger);
class WebGLBoundary extends Component<{children:ReactNode;fallback:ReactNode},{failed:boolean}>{
  state={failed:false};static getDerivedStateFromError(){return {failed:true};}
  render(){return this.state.failed?this.props.fallback:this.props.children;}
}
function hasWebGL(){try{const canvas=document.createElement('canvas');const gl=canvas.getContext('webgl2');if(!gl)return false;gl.getExtension('WEBGL_lose_context')?.loseContext();return true;}catch{return false;}}
export default function HarvestWelcome(){
  const host=useRef<HTMLElement>(null);const viewport=useRef<HTMLDivElement>(null);const progressBar=useRef<HTMLDivElement>(null);const percentLabel=useRef<HTMLSpanElement>(null);
  const [paused,setPaused]=useState(false);
  const [stage,setStage]=useState(0);const lastStage=useRef(0);const [visible,setVisible]=useState(true);const [webgl]=useState(hasWebGL);const [failed,setFailed]=useState(false);
  const compact=useMedia('(max-width: 767px)'),reduced=useMedia('(prefers-reduced-motion: reduce)');
  const state=useRef<DioramaState>({progress:0,active:true,reduced});
  const phase=PHASES[stage];
  useEffect(()=>{const el=viewport.current;if(!el)return;const observer=new IntersectionObserver(([entry])=>{state.current.active=entry.isIntersecting;setVisible(entry.isIntersecting);state.current.invalidate?.();},{rootMargin:'80px'});observer.observe(el);return()=>observer.disconnect();},[]);
  useEffect(()=>{state.current.reduced=reduced||paused;state.current.invalidate?.();},[reduced,paused]);
  useEffect(()=>{
    if(reduced)return;
    const ctx=gsap.context(()=>{
      const clock={progress:0};
      gsap.to(clock,{progress:1,ease:'none',scrollTrigger:{trigger:host.current,start:'top top',end:'bottom bottom',scrub:1,invalidateOnRefresh:true},onUpdate:()=>{
        state.current.progress=clock.progress;state.current.invalidate?.();
        const next=growthAt(clock.progress).stage;
        if(lastStage.current!==next){lastStage.current=next;setStage(next);}
        if(progressBar.current)progressBar.current.style.transform=`scaleX(${clock.progress})`;
        if(percentLabel.current)percentLabel.current.textContent=`${Math.round(clock.progress*100).toString().padStart(2,'0')}%`;
        viewport.current?.style.setProperty('--harvest-reveal',String(growthAt(clock.progress).finish));
      }});
    },host);
    return()=>ctx.revert();
  },[reduced]);
  useEffect(()=>{const visibility=()=>{state.current.active=!document.hidden&&visible;state.current.invalidate?.();};document.addEventListener('visibilitychange',visibility);return()=>document.removeEventListener('visibilitychange',visibility);},[visible]);
  function goTo(index:number){
    const value=index===4?1:index===0?0:(index+.5)/5;
    if(reduced){state.current.progress=value;state.current.invalidate?.();lastStage.current=index;setStage(index);return;}
    if(!host.current)return;
    const top=host.current.getBoundingClientRect().top+window.scrollY;
    window.scrollTo({top:top+Math.max(0,host.current.offsetHeight-window.innerHeight)*value,behavior:'smooth'});
  }
  const unavailable=<div className="scene-unavailable"><strong>This welcome uses real-time 3D.</strong><p>WebGL isn’t available in this browser. You can open the farming assistant on its own page.</p><a className="button button-green" href="/chat">Continue to the assistant <ArrowRight size={16}/></a></div>;
  return <section id="home" ref={host} className={`harvest-scroll ${reduced?'harvest-reduced':''}`} aria-labelledby="welcome-heading">
    <div className="harvest-viewport" ref={viewport}>
      <div className="harvest-grain" aria-hidden="true"/>
      <div className="harvest-topline"><span>KISAN ZINDABAD · AN INTERACTIVE WELCOME</span><div className="welcome-utilities">{!reduced&&<button aria-pressed={paused} onClick={()=>setPaused(!paused)}>{paused?'Resume ambient motion':'Pause ambient motion'}</button>}<a href="/chat">Skip to the assistant <ArrowUpRight size={14}/></a></div></div>
      <div className="harvest-scene" role="region" aria-label="A live 3D cotton crop growing from a seed in a floating cutaway block of soil. Scroll to plant, water, nourish and harvest.">
        <WebGLBoundary fallback={unavailable}>{webgl&&!failed?visible?<Suspense fallback={<div className="scene-loading"><span/>Preparing your 3D field…</div>}><HarvestScene state={state.current} compact={compact} onFailure={()=>setFailed(true)}/></Suspense>:null:unavailable}</WebGLBoundary>
      </div>
      <div className="harvest-instruction" key={stage}>
        <p className="harvest-eyebrow"><span className="live-dot"/>{String(stage+1).padStart(2,'0')} / 05 <span>{phase.label}</span></p>
        <h1 id="welcome-heading">{phase.title}</h1>
        <p className="harvest-urdu" lang="ur" dir="rtl">{phase.urdu}</p>
        <p className="harvest-description"><span className="phase-full">{phase.text}</span><span className="phase-short">{phase.shortText}</span></p>
        <div className="harvest-instruction-note"><span className="instruction-rule"/>{phase.instruction}</div>
        {stage===4?<a className="button button-gold harvest-cta" href="/chat">Get started <ArrowUpRight size={19}/></a>:<button className="harvest-next" onClick={()=>goTo(stage+1)}>{reduced?'Next chapter':'Keep growing'} <ArrowDown size={16}/></button>}
      </div>
      <div className="harvest-specimen" aria-hidden="true"><span>GOSSYPIUM · A STYLIZED COTTON CROP</span><span>SOIL → SEED → SPROUT → GROWTH → HARVEST</span></div>
      <div className="harvest-bottomline"><div className="harvest-controls"><button onClick={()=>goTo(Math.max(0,stage-1))} disabled={stage===0} aria-label="Previous growth chapter"><ChevronLeft size={18}/></button><span>{reduced?'EXPLORE THE GROWTH':'SCROLL TO GROW'} <ArrowDown size={12}/></span><button onClick={()=>goTo(Math.min(4,stage+1))} disabled={stage===4} aria-label="Next growth chapter"><ChevronRight size={18}/></button></div><p>{reduced?'Motion reduced. Use the chapter controls.':'Scroll back to watch the season unfold in reverse.'}</p><button className="harvest-replay" onClick={()=>goTo(0)} aria-label="Replay from bare soil"><RotateCcw size={13}/> Replay</button><span className="harvest-percent" ref={percentLabel}>{reduced?Math.round(state.current.progress*100)+'%':'00%'}</span></div>
      <nav className="harvest-chapters" aria-label="Growth chapters">{PHASES.map((item,i)=><button key={item.name} aria-current={stage===i?'step':undefined} onClick={()=>goTo(i)}><span>{String(i+1).padStart(2,'0')}</span><strong>{item.name}</strong><small>{item.range}%</small></button>)}</nav>
      <div className="harvest-progress" aria-hidden="true"><div ref={progressBar}/></div>
    </div>
    <div className="sr-only" aria-live="polite">Chapter {stage+1} of 5. {phase.name}. {phase.instruction}</div>
  </section>;
}
