import { Component, lazy, Suspense, useEffect, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { useMedia } from '../hooks/useMedia';
import type { LeafAnimation } from './LeafCanvas';
const LeafCanvas=lazy(()=>import('./LeafCanvas'));
gsap.registerPlugin(ScrollTrigger);
export function LeafFallback({small=false}: {small?: boolean}) {
  return <svg className={`leaf-fallback ${small?'leaf-fallback-small':''}`} viewBox="0 0 420 530" fill="none" aria-hidden="true"><defs><linearGradient id={small?'leaf-small':'leaf-main'} x1="100" y1="370" x2="300" y2="70" gradientUnits="userSpaceOnUse"><stop stopColor="#284b25"/><stop offset=".6" stopColor="#68903b"/><stop offset="1" stopColor="#b4ba5b"/></linearGradient></defs><path d="M145 449C34 265 136 131 322 48c27 197 16 365-177 401Z" fill={`url(#${small?'leaf-small':'leaf-main'})`}/><path d="m126 489 176-397m-105 236-88-43m88 43 91-22m-69-29-95-43m95 43 79-23m-55-31-90-29m90 29 67-21m-45-33-60-21m60 21 46-16" stroke="#d3b758" strokeWidth="2" strokeLinecap="round"/><path d="M143 452c40-119 88-226 159-360" stroke="#e2ce8b" strokeWidth="4"/></svg>;
}
class SceneBoundary extends Component<{children: ReactNode;fallback: ReactNode},{failed: boolean}> {
  state={failed:false};static getDerivedStateFromError(){return {failed:true};}
  render(){return this.state.failed?this.props.fallback:this.props.children;}
}
function webglAvailable() {
  try{const canvas=document.createElement('canvas');const gl=canvas.getContext('webgl2')||canvas.getContext('webgl');if(!gl)return false;gl.getExtension('WEBGL_lose_context')?.loseContext();return true;}catch{return false;}
}
export default function GrowingLeaf({settled=false}: {settled?: boolean}) {
  const host=useRef<HTMLDivElement>(null);
  const animation=useRef<LeafAnimation>({growth:settled?1:.43,glow:settled?.65:0,turn:-.36,scale:settled?.9:.91});
  const compact=useMedia('(max-width: 767px)');const reduced=useMedia('(prefers-reduced-motion: reduce)');
  const [available]=useState(webglAvailable);const [visible,setVisible]=useState(false);const [failed,setFailed]=useState(false);
  useEffect(()=>{if(!host.current)return;const observer=new IntersectionObserver(([entry])=>setVisible(entry.isIntersecting),{rootMargin:'100px'});observer.observe(host.current);return()=>observer.disconnect();},[]);
  useEffect(()=>{
    if(settled||reduced)return;
    const mm=gsap.matchMedia();
    mm.add({desktop:'(min-width: 768px)',mobile:'(max-width: 767px)'},()=>{
      const state=animation.current;
      const timeline=gsap.timeline({scrollTrigger:{trigger:'#story',start:'top top',end:'bottom 65%',scrub:1},onUpdate:()=>state.invalidate?.()});
      timeline.to(state,{growth:.86,scale:1.07,turn:.15,duration:.5,ease:'none'})
        .to(state,{growth:1,glow:1,scale:1.11,turn:.33,duration:.5,ease:'none'});
      return()=>timeline.kill();
    });
    return()=>mm.revert();
  },[reduced,settled]);
  return <div ref={host} className={`botanical-canvas ${settled?'botanical-settled':''}`} role="img" aria-label="A crop leaf unfurling, with golden veins representing connections in the knowledge graph">
    <SceneBoundary fallback={<LeafFallback small={settled}/>}>
      {available&&!reduced&&!failed&&visible?<Suspense fallback={<LeafFallback small={settled}/>}><LeafCanvas animation={animation.current} compact={compact||settled} onFailure={()=>setFailed(true)}/></Suspense>:<LeafFallback small={settled}/>}
    </SceneBoundary>
  </div>;
}
