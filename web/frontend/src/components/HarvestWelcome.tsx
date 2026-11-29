import { Component, lazy, Suspense, useEffect, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import { ArrowDown, ArrowUpRight, ChevronLeft, ChevronRight, Pause, Play } from 'lucide-react';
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
  const host=useRef<HTMLElement>(null),viewport=useRef<HTMLDivElement>(null),progressBar=useRef<HTMLDivElement>(null);
  const [paused,setPaused]=useState(false),[stage,setStage]=useState(0),[visible,setVisible]=useState(true),[webgl]=useState(hasWebGL),[failed,setFailed]=useState(false);
  const lastStage=useRef(0),compact=useMedia('(max-width: 767px)'),reduced=useMedia('(prefers-reduced-motion: reduce)');
  const state=useRef<DioramaState>({progress:0,active:true,reduced});const phase=PHASES[stage];
  useEffect(()=>{if(!viewport.current)return;const observer=new IntersectionObserver(([entry])=>{state.current.active=entry.isIntersecting;setVisible(entry.isIntersecting);state.current.invalidate?.();},{rootMargin:'80px'});observer.observe(viewport.current);return()=>observer.disconnect();},[]);
  useEffect(()=>{state.current.reduced=reduced||paused;state.current.invalidate?.();},[reduced,paused]);
  useEffect(()=>{
    if(reduced)return;
    const ctx=gsap.context(()=>{
      const clock={progress:0};
      gsap.to(clock,{progress:1,ease:'none',scrollTrigger:{trigger:host.current,start:'top top',end:'bottom bottom',scrub:1,invalidateOnRefresh:true},onUpdate:()=>{
        state.current.progress=clock.progress;state.current.invalidate?.();const next=growthAt(clock.progress).stage;
        if(lastStage.current!==next){lastStage.current=next;setStage(next);}
        if(progressBar.current)progressBar.current.style.transform=`scaleX(${clock.progress})`;
      }});
    },host);return()=>ctx.revert();
  },[reduced]);
  useEffect(()=>{const visibility=()=>{state.current.active=!document.hidden&&visible;state.current.invalidate?.();};document.addEventListener('visibilitychange',visibility);return()=>document.removeEventListener('visibilitychange',visibility);},[visible]);
  function goTo(index:number){
    const value=index===4?1:index===0?0:(index+.5)/5;
    if(reduced){state.current.progress=value;state.current.invalidate?.();lastStage.current=index;setStage(index);return;}
    if(host.current){const top=host.current.getBoundingClientRect().top+window.scrollY;window.scrollTo({top:top+Math.max(0,host.current.offsetHeight-window.innerHeight)*value,behavior:'smooth'});}
  }
  const unavailable=<p className="cinema-unavailable">The 3D scene is unavailable in this browser. Continue through the chapters to open the assistant.</p>;
  return <section id="home" ref={host} className={`harvest-scroll welcome-cinema ${reduced?'harvest-reduced':''}`} aria-labelledby="welcome-heading">
    <div className="harvest-viewport" ref={viewport}>
      <div className="cinema-wordmark">Kisan Zindabad<span>FOR THE HANDS THAT FEED US</span></div>
      <div className="harvest-scene" role="region" aria-label="A sculpted cotton seed settles into rich soil, takes root and grows into a flourishing cotton crop.">
        <WebGLBoundary fallback={unavailable}>{webgl&&!failed?visible?<Suspense fallback={<p className="scene-loading">Bringing your field to life…</p>}><HarvestScene state={state.current} compact={compact} onFailure={()=>setFailed(true)}/></Suspense>:null:unavailable}</WebGLBoundary>
      </div>
      <div className="harvest-instruction" key={stage}>
        <p className="harvest-eyebrow"><span className="cinema-chapter-number">0{stage+1}</span>{phase.label}</p>
        <h1 id="welcome-heading">{phase.title}</h1>
        <p className="harvest-urdu" lang="ur" dir="rtl">{phase.urdu}</p>
        <p className="harvest-description"><span className="phase-full">{phase.text}</span><span className="phase-short">{phase.shortText}</span></p>
        {stage===4&&<a className="button button-gold harvest-cta" href="/chat">Open Kisan Assistant <ArrowUpRight size={19}/></a>}
      </div>
      <div className="cinema-controls">
        <div className="cinema-scroll-cue">{stage===4?'Your next chapter awaits.':reduced?'Explore at your own pace.':'Scroll to let it grow.'}{!reduced&&stage<4&&<ArrowDown size={15}/>}</div>
        <div className="cinema-progress" aria-label={`Chapter ${stage+1} of 5: ${phase.name}`}>{PHASES.map((item,i)=><span key={item.name} className={i===stage?'current':i<stage?'visited':''}/>)}</div>
        <div className="cinema-actions"><button onClick={()=>goTo(Math.max(0,stage-1))} disabled={stage===0} aria-label="Previous chapter"><ChevronLeft size={17}/></button><button onClick={()=>goTo(Math.min(4,stage+1))} disabled={stage===4} aria-label="Next chapter"><ChevronRight size={17}/></button>{!reduced&&<button aria-pressed={paused} onClick={()=>setPaused(!paused)} aria-label={paused?'Resume ambient animation':'Pause ambient animation'}>{paused?<Play size={14}/>:<Pause size={14}/>}</button>}</div>
      </div>
      <div className="harvest-progress" aria-hidden="true"><div ref={progressBar}/></div>
    </div>
    <div className="sr-only" aria-live="polite">Chapter {stage+1} of 5. {phase.name}. {phase.instruction}</div>
  </section>;
}
