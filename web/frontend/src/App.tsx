import { lazy, Suspense, useEffect } from 'react';
import { ArrowUpRight, Sprout } from 'lucide-react';
import { Brand, Header } from './components/Brand';
import { completeWelcome, hasCompletedWelcome, pageFor, shouldSkipWelcome } from './lib/navigation';
const HarvestWelcome=lazy(()=>import('./components/HarvestWelcome'));
const Assistant=lazy(()=>import('./components/Assistant'));
export default function App() {
  const page=pageFor(window.location.pathname);
  const skip=shouldSkipWelcome(window.location.pathname,window.location.search,hasCompletedWelcome());
  useEffect(()=>{
    if(skip){window.location.replace('/chat');return;}
    if(page==='chat')completeWelcome();
    document.title=page==='chat'?'Kisan Assistant — Your farming companion':'Kisan Zindabad — A season of knowledge';
  },[page,skip]);
  if(skip)return <p className="page-loading" role="status">Opening your Kisan Assistant…</p>;
  return <div className={`app-page page-${page}`}><a className="skip-link" href={page==='chat'?'#question':'/chat'}>{page==='chat'?'Skip to your question':'Skip to the assistant'}</a><Header page={page}/><main id="main-content"><Suspense fallback={<p className="page-loading" role="status">{page==='chat'?'Getting your farm conversation ready…':'Preparing your growing story…'}</p>}>{page==='chat'?<Assistant/>:<HarvestWelcome/>}</Suspense></main><footer className="site-footer"><div className="shell footer-top"><Brand light/><p>For the hands that feed us.<br/><span>علم سے جڑی کھیتی، بہتر کل کی امید</span></p><a href={page==='chat'?'/?welcome=1':'/chat'}>{page==='chat'?'Replay the growing story':'Let’s grow together'} <ArrowUpRight size={18}/></a></div><div className="shell footer-bottom"><span><Sprout size={13}/> An agriculture knowledge & reasoning research project</span><span>AI-3001 · Fall 2026 · krr-06</span><a href="https://github.com/Muhammad-Umair-Ahmad/KRR-Project" target="_blank" rel="noopener noreferrer">Project source <ArrowUpRight size={12}/></a></div></footer></div>;
}
