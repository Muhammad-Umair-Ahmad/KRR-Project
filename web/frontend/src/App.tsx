import { lazy, Suspense, useEffect } from 'react';
import ChatWorkspace from './components/ChatWorkspace';
import { pageFor } from './lib/navigation';
const HarvestWelcome=lazy(()=>import('./components/HarvestWelcome'));
const Assistant=lazy(()=>import('./components/Assistant'));
export default function App() {
  const page=pageFor(window.location.pathname);
  useEffect(()=>{document.title=page==='chat'?'Kisan Assistant — Your farming companion':'Kisan Zindabad — A season of knowledge';},[page]);
  if(page==='welcome')return <div className="app-page page-welcome"><main id="main-content"><Suspense fallback={<p className="page-loading intro-loading" role="status">Preparing your growing story…</p>}><HarvestWelcome/></Suspense></main></div>;
  return <div className="app-page page-chat"><ChatWorkspace><Suspense fallback={<p className="page-loading workspace-loading" role="status">Getting your farm conversation ready…</p>}><Assistant/></Suspense></ChatWorkspace></div>;
}
