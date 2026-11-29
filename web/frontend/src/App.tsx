import { lazy, Suspense, useEffect } from 'react';
import { ArrowUpRight, Sprout } from 'lucide-react';
import { Brand, Header } from './components/Brand';
import { pageFor } from './lib/navigation';
const HarvestWelcome=lazy(()=>import('./components/HarvestWelcome'));
const Assistant=lazy(()=>import('./components/Assistant'));
export default function App() {
  const page=pageFor(window.location.pathname);
  useEffect(()=>{document.title=page==='chat'?'Kisan Assistant — Your farming companion':'Kisan Zindabad — A season of knowledge';},[page]);
  if(page==='welcome')return <div className="app-page page-welcome"><main id="main-content"><Suspense fallback={<p className="page-loading intro-loading" role="status">Preparing your growing story…</p>}><HarvestWelcome/></Suspense></main></div>;
  return <div className="app-page page-chat"><a className="skip-link" href="#question">Skip to your question</a><Header page="chat"/><main id="main-content"><Suspense fallback={<p className="page-loading" role="status">Getting your farm conversation ready…</p>}><Assistant/></Suspense></main><footer className="site-footer"><div className="shell footer-top"><Brand light/><p>For the hands that feed us.<br/><span>علم سے جڑی کھیتی، بہتر کل کی امید</span></p><a href="/?welcome=1">Replay the growing story <ArrowUpRight size={18}/></a></div><div className="shell footer-bottom"><span><Sprout size={13}/> An agriculture knowledge & reasoning research project</span><span>AI-3001 · Fall 2026 · krr-06</span><a href="https://github.com/Muhammad-Umair-Ahmad/KRR-Project" target="_blank" rel="noopener noreferrer">Project source <ArrowUpRight size={12}/></a></div></footer></div>;
}
