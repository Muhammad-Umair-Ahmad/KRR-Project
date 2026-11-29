/* Research workspace chrome and report rendering. All values come from /api/graph. */
(() => {
  const escape = value => String(value ?? '').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const numeric = value => typeof value === 'number' && Number.isFinite(value);
  const number = value => numeric(value) ? value.toLocaleString('en-US') : '—';
  const percent = value => numeric(value) ? `${(value*100).toFixed(0)}%` : 'Not recorded';
  const toolNames = {graph:'Knowledge overview',ask:'Evidence search',compare:'Model comparison',planner:'Sowing planner',farm:'Rule workbench'};
  const menu=document.getElementById('lab-menu'),trigger=document.getElementById('lab-menu-trigger');
  let returnMenuFocus=true;
  function closeMenu(restore=true){returnMenuFocus=restore;if(menu?.open)menu.close();}
  trigger?.addEventListener('click',()=>{returnMenuFocus=true;menu.showModal();trigger.setAttribute('aria-expanded','true');document.getElementById('lab-menu-close').focus({preventScroll:true});});
  document.getElementById('lab-menu-close')?.addEventListener('click',()=>closeMenu());
  menu?.addEventListener('close',()=>{trigger.setAttribute('aria-expanded','false');if(returnMenuFocus)trigger.focus({preventScroll:true});});
  menu?.addEventListener('cancel',()=>{returnMenuFocus=true;});
  menu?.addEventListener('keydown',event=>{if(event.key==='Escape'){event.preventDefault();closeMenu();}});
  menu?.addEventListener('click',event=>{if(event.target===menu)closeMenu();});
  window.addEventListener('resize',()=>{if(innerWidth>767)closeMenu(false);});
  document.addEventListener('click',event=>{
    const action=event.target.closest('[data-lab-view]');if(!action)return;
    const view=action.dataset.labView;if(!Object.hasOwn(toolNames,view))return;
    event.preventDefault();window.show(view);closeMenu(false);
    const heading=document.querySelector(`#view-${view} h1`);if(heading){heading.tabIndex=-1;heading.focus({preventScroll:true});}
  });
  function viewChanged(view){
    const location=document.getElementById('lab-location');if(location)location.textContent=toolNames[view]||'Research lab';
    document.querySelectorAll('.lab-mobile-tools [data-lab-view]').forEach(link=>{if(link.dataset.labView===view)link.setAttribute('aria-current','location');else link.removeAttribute('aria-current');});
    document.getElementById('research-workspace').scrollTop=0;
    document.title=`${toolNames[view]||'Research lab'} — Kisan Zindabad`;
  }
  const chip=(label,kind='neutral')=>`<span class="lab-chip ${kind}">${escape(label)}</span>`;
  function check(label,value,yes,no){const text=value===true?yes:value===false?no:'Not recorded';return `<div class="lab-check"><span>${escape(label)}</span>${chip(text,value===true?'positive':value===false?'attention':'neutral')}</div>`;}
  function renderOverview(data){
    const c=data.classes||{},s=data.stats||{},inference=data.inference,validation=data.validation;
    const kpis=[[s.explicit_triples,'Stored triples','Explicit graph loaded by the app'],[s.inferred_triples,'Derived triples','Separate OWL / RDFS inference delta'],[c.AdvisoryClaim,'Scoped advisory claims','Claims retain source conditions'],[c.PlantingWindow,'Calendar windows','Historical source coverage']];
    let html=`<div class="lab-metric-grid">${kpis.map(([value,label,note])=>`<article class="lab-metric"><span>${escape(label)}</span><strong>${number(value)}</strong><small>${escape(note)}</small></article>`).join('')}</div>
      <div class="lab-basis"><span class="lab-live-dot"></span> Live graph counts <span>·</span> ${escape(data.llm||'Model not recorded')} <span>·</span> ${numeric(s.load_seconds)?`Graph loaded in ${s.load_seconds}s`:'Loaded graph snapshot'}</div>
      <section class="lab-card lab-pipeline"><div class="lab-card-head"><div><p class="lab-section-kicker">THE REPRESENTATION PATH</p><h2>From source records to an inspectable answer.</h2></div>${chip('Explicit ≠ inferred ≠ predicted')}</div><div class="lab-pipeline-steps"><span><b>01</b> Source records<small>Calendar, varieties, guides</small></span><i aria-hidden="true">→</i><span><b>02</b> RDF facts<small>Entities + provenance</small></span><i aria-hidden="true">→</i><span><b>03</b> Named rules<small>OWL / RDFS + context</small></span><i aria-hidden="true">→</i><span><b>04</b> Cited evidence<small>Matches, gaps, explanations</small></span></div><p class="lab-caption">Materialized graph inferences and contextual application decisions are separate. TransE predictions never become verified advisory facts.</p></section>
      <div class="lab-two-column"><section class="lab-card"><div class="lab-card-head"><div><p class="lab-section-kicker">LOADED KNOWLEDGE</p><h2>What is represented?</h2></div>${chip('Live counts','positive')}</div><dl class="lab-inventory">${[['Crop','Crops'],['SeedVariety','Seed varieties'],['VarietyRecord','Variety listing records'],['AgroEcologicalZone','Agro-ecological zones'],['Organization','Breeding organizations'],['Disease','Diseases'],['Pest','Pests'],['SourceDocument','Source documents'],['DocumentChunk','PDF passages'],['QAPair','Unvalidated Q&A records']].map(([key,label])=>`<div><dt>${label}</dt><dd>${number(c[key])}</dd></div>`).join('')}</dl><p class="lab-caption">Archive Q&A rows are a review pool, not trusted agricultural facts. Dataset size does not establish answer quality.</p></section>
      <section class="lab-card"><div class="lab-card-head"><div><p class="lab-section-kicker">STRUCTURE & CONSISTENCY</p><h2>Validation checkpoints</h2></div>${chip('Saved report')}</div>${validation?`
        ${check('SHACL shapes',validation.shacl_conforms,'Conforms','Violations found')}
        ${check('HermiT consistency',validation.hermit_consistent,'Consistent','Inconsistent')}
        ${validation.hermit?`<p class="lab-caption">${escape(validation.hermit)}</p>`:''}
        ${check('Simple functional properties',validation.functional_properties_are_simple,'Valid','Review needed')}
        <div class="lab-check"><span>Disjointness violations</span><strong>${number(validation.disjointness_violations)}</strong></div>
        <div class="lab-check"><span>Functional violations</span><strong>${number(validation.functional_violations)}</strong></div>
        <details class="lab-details"><summary>What do these checks establish?</summary><p>They check recorded graph structure and logical consistency. Agronomic truth, source currency and model entailment require separate review.</p><pre>${escape(JSON.stringify(validation,null,2))}</pre></details>`:`<p class="lab-empty">No saved validation report is available. Run the validation pipeline to populate this section.</p>`}
        <div class="lab-coverage-note"><strong>${number(c.TreatmentAuthorization)} treatment authorization records loaded</strong><p>Product label, jurisdiction, crop, problem and validity matching are separate requirements. Missing evidence does not imply that every treatment is prohibited.</p></div></section></div>`;
    if(inference?.by_rule){
      const rules=Object.entries(inference.by_rule).filter(([,count])=>numeric(count)).sort((a,b)=>b[1]-a[1]);const max=Math.max(1,...rules.map(([,count])=>count));
      const names={'rdfs9-subclass':'Subclass membership','rdfs7-subproperty':'Sub-property','owl-inverse':'Inverse properties','owl-property-chain':'Property chains','rdfs3-range':'Property range','owl-transitive':'Transitive closure','owl-sameas':'Equivalent entities'};
      html+=`<section class="lab-card"><div class="lab-card-head"><div><p class="lab-section-kicker">SYMBOLIC REASONING</p><h2>Which rules derive the connections?</h2></div>${chip('Saved materialization')}</div><div class="lab-rule-chart">${rules.map(([rule,count])=>`<div><span>${names[rule]||escape(rule)}<small>${escape(rule)}</small></span><div class="lab-rule-track" aria-hidden="true"><i style="width:${count/max*100}%"></i></div><strong>${number(count)}</strong></div>`).join('')}</div><p class="lab-caption">${number(inference.inferred_triples)} inferred triples recorded across ${number(inference.rounds)} rounds. Named rule graphs retain the provenance of the inference delta.</p></section>`;
    }
    const journey=data.journey_evaluation;
    if(journey){html+=`<section class="lab-card"><div class="lab-card-head"><div><p class="lab-section-kicker">CONTEXTUAL WORKFLOW</p><h2>Farmer-journey regression checks</h2></div>${chip('Authored fixtures')}</div><div class="lab-result-metrics">${[[journey.cases,'Scenarios'],[percent(journey.fixture_agreement),'Fixture agreement'],[percent(journey.candidate_evidence_coverage),'Candidate evidence coverage'],[percent(journey.citation_integrity),'Citation ID integrity']].map(([value,label])=>`<div><strong>${escape(value)}</strong><span>${label}</span></div>`).join('')}</div><div class="lab-status-counts">${Object.entries(journey.completeness_by_status||{}).map(([status,count])=>`<span>${escape(status.replaceAll('_',' '))}<b>${number(count)}</b></span>`).join('')}</div><p class="lab-review-note">These are authored regression scenarios, not a representative or held-out estimate of farmer-question accuracy. Independent agronomic review is pending.</p></section>`;}
    const metrics=data.linkpred?.test_metrics_mean_std;
    if(metrics){const rows=[];for(const [relation,label] of [['varietyListedInRegion','Listed province'],['varietyBredBy','Breeding organization']])for(const [method,name] of [['transe','TransE'],['frequency','Frequency baseline'],['random','Random baseline']]){
      const values=metrics[relation]?.[method];if(!values)continue;
      const mrr=values.MRR;rows.push(`<tr><th scope="row">${label}</th><td>${name}</td><td class="lab-number">${numeric(mrr?.mean)?mrr.mean.toFixed(3):'—'}${numeric(mrr?.std)?` <small>± ${mrr.std.toFixed(3)}</small>`:''}</td><td class="lab-number">${percent(values['Hits@1']?.mean)}</td></tr>`);
    }html+=`<section class="lab-card"><div class="lab-card-head"><div><p class="lab-section-kicker">STATISTICAL COMPLETION</p><h2>Predicting held-out graph links</h2></div>${chip('Predicted ≠ verified','attention')}</div><div class="lab-table-scroll" role="region" aria-label="Link prediction metrics" tabindex="0"><table class="lab-table"><caption>Saved type-constrained ranking metrics${Array.isArray(data.linkpred.seeds)?` across ${data.linkpred.seeds.length} seeds`:''}.</caption><thead><tr><th>Target relation</th><th>Method</th><th>MRR ± standard deviation</th><th>Hits@1</th></tr></thead><tbody>${rows.join('')}</tbody></table></div><p class="lab-caption">MRR measures ranking of held-out links, not farming-advice correctness. These predictions remain separate from the evidence used for recommendations.</p><details class="lab-details"><summary>Recorded model setup</summary><p>${escape(data.linkpred.model)}</p><p>${number(data.linkpred.triples)} selected graph triples · ${number(data.linkpred.entities)} entities.</p></details></section>`;}
    const evaluation=data.eval;
    if(evaluation){html+=`<section class="lab-card"><div class="lab-card-head"><div><p class="lab-section-kicker">LANGUAGE MODEL EXPERIMENT</p><h2>Saved LLM-only versus grounded run</h2></div>${chip('Human review pending','attention')}</div><p class="lab-experiment-model">${escape(evaluation.model||'Model not recorded')} · ${number(evaluation.n)} questions · ${escape(String(evaluation.question_set||'Saved question set').split(/[\\/]/).at(-1))}</p><div class="lab-comparison-scores"><div><span>Language model alone</span><strong>${number(evaluation.correct_A_auto)} <small>/ ${number(evaluation.n)}</small></strong></div><div><span>With graph evidence</span><strong>${number(evaluation.correct_B_auto)} <small>/ ${number(evaluation.n)}</small></strong></div></div><p class="lab-review-note">These are automatic first-pass checks of saved responses. Valid citation IDs do not establish entailment. Review the raw answers and human-review worksheet before reporting correctness.</p>${numeric(evaluation.answers_with_unsupported_numbers_A)&&numeric(evaluation.answers_with_unsupported_numbers_B)?`<p class="lab-caption">Answers flagged for unsupported numbers: ${evaluation.answers_with_unsupported_numbers_A} LLM-only; ${evaluation.answers_with_unsupported_numbers_B} grounded.</p>`:''}<button class="lab-inline-action" type="button" data-lab-view="compare">Run a side-by-side question ↗</button></section>`;}
    html+=`<div class="lab-method-note"><strong>Read each result in its own scope.</strong><p>Live counts describe loaded data. Saved logical checks describe graph structure. Regression fixtures check expected software behavior. Neither link-prediction rankings nor automatic language-model scores establish independent agronomic accuracy.</p></div>`;
    return html;
  }
  window.researchLab={renderOverview,viewChanged,closeMenu};
})();
