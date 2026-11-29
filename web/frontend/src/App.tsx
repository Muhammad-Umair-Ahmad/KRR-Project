import { ArrowUpRight, Sprout } from 'lucide-react';
import { Brand, Header } from './components/Brand';
import Story from './components/Story';
import Assistant from './components/Assistant';
export default function App() {
  return <><a className="skip-link" href="#assistant">Skip to the assistant</a><Header/><main><Story/><Assistant/></main><footer className="site-footer"><div className="shell footer-top"><Brand light/><p>For the hands that feed us.<br/><span>علم سے جڑی کھیتی، بہتر کل کی امید</span></p><a href="#assistant">Let’s grow together <ArrowUpRight size={18}/></a></div><div className="shell footer-bottom"><span><Sprout size={13}/> An agriculture knowledge & reasoning research project</span><span>AI-3001 · Fall 2026 · krr-06</span><a href="https://github.com/Muhammad-Umair-Ahmad/KRR-Project" target="_blank" rel="noopener noreferrer">Project source <ArrowUpRight size={12}/></a></div></footer></>;
}
