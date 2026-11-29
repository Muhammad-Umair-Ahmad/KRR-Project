import { ArrowUpRight } from 'lucide-react';
export function Brand({ light=false }: {light?: boolean}) {
  return <a className={`brand ${light?'brand-light':''}`} href="#home" aria-label="Kisan Zindabad home"><span className="brand-mark"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M9 24C4 13 15 6 25 5c1 13-5 22-16 19Z"/><path d="m9 25 12-14M14 19v-6m0 6 7 1"/></svg></span><span>Kisan<span className="brand-second">Zindabad<span className="brand-dot">.</span></span></span></a>;
}
export function Header() {
  return <header className="site-header"><div className="shell header-inner"><Brand/><nav aria-label="Main navigation"><a className="nav-story" href="#our-roots">Our roots</a><a className="nav-story" href="#how-it-works">How it works</a><a className="research-link" href="/explorer#graph">Research lab <ArrowUpRight size={14}/></a></nav><a className="button button-small button-green" href="#assistant">Ask a question <ArrowUpRight size={16}/></a></div></header>;
}
