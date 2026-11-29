import { ArrowDown, ArrowUpRight, ArrowRight, MapPin, Network, BookOpen, Check, Sprout, CloudSun, Droplets } from 'lucide-react';
import GrowingLeaf from './GrowingLeaf';
import { CropIcon } from './CropIcon';
export default function Story() {
  return <div className="story-wrap" id="home"><div className="shell story-grid" id="story">
    <section className="chapter hero" aria-labelledby="hero-title">
      <div className="eyebrow"><span className="live-dot"/> CULTIVATED FOR PAKISTAN</div>
      <h1 id="hero-title">Smart farming.<br/>Rooted in<br/><span className="knowledge-word">knowledge<svg viewBox="0 0 400 14" preserveAspectRatio="none" aria-hidden="true"><path d="M3 10Q190-3 397 8"/></svg></span><span className="gold-period">.</span></h1>
      <p className="hero-urdu" lang="ur" dir="rtl">کسان کا ساتھی، علم کی روشنی میں</p>
      <p className="hero-description">From what to sow to what your crop needs.<br className="desktop-break"/> Thoughtful guidance, connected to agricultural sources.<br className="desktop-break"/> Built for the fields of Punjab and Sindh.</p>
      <div className="hero-actions"><a href="#assistant" className="button button-gold">Ask the Kisan Assistant <ArrowUpRight size={19}/></a><a href="#our-roots" className="text-link">See how it grows <ArrowDown size={16}/></a></div>
      <div className="hero-foot"><span><MapPin size={14}/> Punjab & Sindh</span><span><BookOpen size={14}/> Sources you can inspect</span></div>
    </section>
    <aside className="leaf-stage" aria-label="Botanical knowledge illustration"><div className="leaf-stage-inner">
      <div className="specimen-top"><span>GROWING IDEAS. GROUNDED ANSWERS.</span><span className="specimen-no">FIG. 01 / BOTANICAL STUDY</span></div>
      <div className="sun-disc"/><div className="orbit orbit-outer"/><div className="orbit orbit-inner"/>
      <svg className="contour-lines" viewBox="0 0 600 600" fill="none" aria-hidden="true">{Array.from({length:8},(_,i)=><ellipse key={i} cx="300" cy="410" rx={110+i*27} ry={35+i*15} transform="rotate(-24 300 410)"/>)}</svg>
      <GrowingLeaf/>
      <div className="botanical-label label-soil"><span className="node-dot"/><div>Rooted in evidence<small>Not guesswork</small></div></div>
      <div className="botanical-label label-knowledge"><Network size={17}/><div>Knowledge, connected<small>Facts → rules → guidance</small></div></div>
      <div className="leaf-caption"><span className="caption-line"/><p>A little growth.<br/><strong>A world of connections.</strong></p><span className="scroll-hint">SCROLL TO UNFURL <ArrowDown size={12}/></span></div>
    </div></aside>
    <section className="chapter problem" id="our-roots" aria-labelledby="roots-title">
      <div className="chapter-index"><span>01 — OUR ROOTS</span><Sprout size={18}/></div>
      <h2 id="roots-title">Every field has<br/>a different story.</h2>
      <p>Different soil. A changing season. A seed that worked for your neighbour might need a second look on your land.</p>
      <p>Good advice begins with your context. We connect the details of your field to the agricultural knowledge behind the answer.</p>
      <div className="field-factors"><span><Sprout size={18}/> Your crop</span><span><MapPin size={18}/> Your region</span><span><Droplets size={18}/> Your water</span><span><CloudSun size={18}/> Your season</span></div>
      <p className="context-note">Calendar and guide-based context. Live weather is not connected.</p>
    </section>
    <section className="chapter engine" id="how-it-works" aria-labelledby="engine-title">
      <div className="chapter-index"><span>02 — CONNECTED KNOWLEDGE</span><Network size={18}/></div>
      <h2 id="engine-title">An answer is only<br/>as good as its roots.</h2>
      <p>Our knowledge graph connects crop calendars, variety records and reviewed agricultural guidance. Explicit rules check what matches your farm before an answer reaches you.</p>
      <div className="reasoning-steps"><div><span className="step-icon"><BookOpen size={18}/></span><p><strong>Find the evidence</strong><span>Retrieve relevant agricultural records.</span></p><span className="step-number">01</span></div><div><span className="step-icon"><Network size={18}/></span><p><strong>Follow the connections</strong><span>Apply crop, location and timing rules.</span></p><span className="step-number">02</span></div><div><span className="step-icon"><Check size={18}/></span><p><strong>Show the reasoning</strong><span>Cite sources. Explain limits. Ask what’s missing.</span></p><span className="step-number">03</span></div></div>
      <p className="engine-footnote">Grounding reduces unsupported answers. It does not make every source current or every diagnosis certain.</p>
      <a className="text-link" href="/explorer#graph">Explore the research behind it <ArrowUpRight size={16}/></a>
    </section>
  </div><div className="crop-ribbon"><div className="shell crop-ribbon-inner"><p>Local crops.<br/><strong>Connected understanding.</strong></p><div>{[['Wheat','Gandum','گندم'],['Cotton','Kapas','کپاس'],['Rice','Chawal','چاول']].map(([crop,roman,urdu])=><a key={crop} href={`#assistant`} onClick={()=>window.dispatchEvent(new CustomEvent('kisan:crop',{detail:crop}))}><CropIcon crop={crop} size={26}/><span><strong>{crop}</strong><small>{roman} <span lang="ur" dir="rtl">{urdu}</span></small></span><ArrowRight size={16}/></a>)}</div></div></div></div>;
}
