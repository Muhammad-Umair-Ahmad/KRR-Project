import { useEffect, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import { ArrowUpRight, Home, Menu, MessageCircle, Network, Sprout, X } from 'lucide-react';
import { Brand } from './Brand';
import { useMedia } from '../hooks/useMedia';
function SidebarContent({close}:{close?:()=>void}){
  return <><div className="workspace-brand"><Brand/>{close&&<button className="workspace-close" aria-label="Close menu" onClick={close} autoFocus><X size={20}/></button>}</div>
    <p className="workspace-nav-label">YOUR KISAN COMPANION</p>
    <nav className="workspace-navigation" aria-label="Main navigation">
      <a href="/" aria-label="Home & introduction" onClick={close}><Home size={19}/><span>Home & introduction<small>Replay the growing story</small></span></a>
      <a href="/chat" aria-label="Chat assistant" aria-current="page" onClick={close}><MessageCircle size={19}/><span>Chat assistant<small>Your farm conversation</small></span></a>
      <a href="/explorer#graph" aria-label="Research lab" onClick={close}><Network size={19}/><span>Research lab<small>Graph, rules & comparisons</small></span><ArrowUpRight size={13}/></a>
    </nav>
    <div className="workspace-sidebar-note"><Sprout size={25} strokeWidth={1.4}/><p>For the hands<br/>that feed us.</p><span lang="ur" dir="rtl">کسان کا ساتھی</span></div>
    <div className="workspace-sidebar-foot"><span>Planning: Wheat · Rice · Cotton</span><small>Health: + Tomato · Potato</small></div>
  </>;
}
export default function ChatWorkspace({children}:{children:ReactNode}){
  const compact=useMedia('(max-width: 767px)');const [open,setOpen]=useState(false);
  const dialog=useRef<HTMLDialogElement>(null),trigger=useRef<HTMLButtonElement>(null);
  useEffect(()=>{if(!compact)setOpen(false);},[compact]);
  useEffect(()=>{
    const element=dialog.current;if(!element)return;
    if(open&&!element.open){element.showModal();element.querySelector<HTMLButtonElement>('.workspace-close')?.focus({preventScroll:true});}
    else if(!open&&element.open){element.close();trigger.current?.focus({preventScroll:true});}
  },[open]);
  return <div className="chat-workspace"><a className="skip-link" href="#question">Skip to your question</a>
    <aside className="workspace-sidebar" aria-label="Application sidebar" hidden={compact}><SidebarContent/></aside>
    <div className="workspace-main">
      <div className="workspace-mobile-bar" hidden={!compact}><button ref={trigger} className="workspace-menu-trigger" aria-label="Open navigation menu" aria-controls="workspace-menu" aria-expanded={open} onClick={()=>setOpen(true)}><Menu size={21}/><span>Menu</span></button><span>Kisan Zindabad<span className="workspace-mobile-dot">.</span></span></div>
      <main id="main-content" className="workspace-content">{children}</main>
    </div>
    <dialog ref={dialog} id="workspace-menu" className="workspace-mobile-menu" aria-modal="true" aria-label="Navigation menu" onCancel={()=>setOpen(false)} onClose={()=>setOpen(false)} onKeyDown={event=>{if(event.key==='Escape'){event.preventDefault();setOpen(false);}}} onClick={event=>{if(event.target===event.currentTarget)setOpen(false);}}><div className="workspace-dialog-content"><SidebarContent close={()=>setOpen(false)}/></div></dialog>
  </div>;
}
