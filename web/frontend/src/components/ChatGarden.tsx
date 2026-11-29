import { Component, lazy, Suspense, useEffect, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import { Pause, Play } from 'lucide-react';
import { useMedia } from '../hooks/useMedia';
import type { DioramaState } from './diorama/HarvestScene';
const HarvestScene=lazy(()=>import('./diorama/HarvestScene'));
class GardenBoundary extends Component<{children:ReactNode;fallback:ReactNode},{failed:boolean}>{
  state={failed:false};static getDerivedStateFromError(){return {failed:true};}
  render(){return this.state.failed?this.props.fallback:this.props.children;}
}
function supportsWebGL(){try{const canvas=document.createElement('canvas');const gl=canvas.getContext('webgl2');if(!gl)return false;gl.getExtension('WEBGL_lose_context')?.loseContext();return true;}catch{return false;}}
export default function ChatGarden({busy}:{busy:boolean}){
  const host=useRef<HTMLDivElement>(null);const [visible,setVisible]=useState(false);const [paused,setPaused]=useState(false);const [failed,setFailed]=useState(false);const [available]=useState(supportsWebGL);
  const reduced=useMedia('(prefers-reduced-motion: reduce)');
  const state=useRef<DioramaState>({progress:1,active:false,reduced,companion:true,busy});
  useEffect(()=>{state.current.busy=busy;state.current.reduced=reduced||paused;state.current.invalidate?.();},[busy,reduced,paused]);
  useEffect(()=>{
    if(!host.current)return;
    const update=(active:boolean)=>{state.current.active=active&&!document.hidden;state.current.invalidate?.();};
    const observer=new IntersectionObserver(([entry])=>{setVisible(entry.isIntersecting);update(entry.isIntersecting);},{rootMargin:'40px'});
    observer.observe(host.current);const visibility=()=>update(!!host.current&&host.current.getBoundingClientRect().bottom>0&&host.current.getBoundingClientRect().top<innerHeight);
    document.addEventListener('visibilitychange',visibility);return()=>{observer.disconnect();document.removeEventListener('visibilitychange',visibility);};
  },[]);
  const fallback=<p className="chat-garden-fallback">A little knowledge.<br/><strong>A season of possibility.</strong></p>;
  return <div className={`chat-garden ${busy?'garden-thinking':''}`} ref={host}>
    <div className="chat-garden-scene" role="img" aria-label="An animated miniature 3D cotton garden with softly swaying leaves and golden knowledge particles">
      <GardenBoundary fallback={fallback}>{available&&!failed?visible?<Suspense fallback={<p className="chat-garden-loading">Growing your companion…</p>}><HarvestScene state={state.current} compact onFailure={()=>setFailed(true)}/></Suspense>:null:fallback}</GardenBoundary>
    </div>
    <div className="chat-garden-caption"><span className="live-dot"/><span>{busy?'Following the evidence…':'A little clarity, growing with you.'}</span></div>
    {available&&!failed&&<button className="garden-motion-toggle" aria-pressed={paused||reduced} disabled={reduced} onClick={()=>setPaused(!paused)} aria-label={reduced?'Animation reduced by your device preference':paused?'Resume garden animation':'Pause garden animation'}>{paused||reduced?<Play size={12}/>:<Pause size={12}/>}<span>{reduced?'Motion reduced':paused?'Resume':'Pause'}</span></button>}
  </div>;
}
