// Persistent farm sessions, scoped rule decisions and explicit why/why-not evidence.
let farmSession = null, farmBusy = false, farmOptions = null;
const farmFields = {field_name:'f-field',language:'f-language',onset:'f-onset',spread:'f-spread', province:'f-province', zone:'f-zone', district:'f-district', date:'f-date', crop:'f-crop', variety:'f-variety', irrigation:'f-irrigation', stage:'f-stage', plant_part:'f-part', problem:'f-problem', resistance_target:'f-resistance', units:'f-units' };
const savedFarmId = () => { try { return localStorage.getItem('kisan-farm-session'); } catch { return null; } };
function retainFarmId(id) { try { if(id) localStorage.setItem('kisan-farm-session',id); else localStorage.removeItem('kisan-farm-session'); } catch {} }
function farmContext() {
  const ctx = Object.fromEntries(Object.entries(farmFields).map(([key,id]) => [key,$(`#${id}`).value.trim()]));
  ctx.symptoms = $('#f-symptoms').value.split(',').map(s=>s.trim()).filter(Boolean);
  ctx.absent_symptoms=$('#f-absent').value.split(',').map(s=>s.trim()).filter(Boolean);
  ctx.uncertain_symptoms=$('#f-unknown').value.split(',').map(s=>s.trim()).filter(Boolean);
  ctx.soil_test = $('#f-soil').checked;
  return ctx;
}
function fillFarm(ctx) {
  $('#f-province').value=ctx.province || '';
  fillZones(ctx.zone || '');
  for(const [key,id] of Object.entries(farmFields)) if(!['province','zone'].includes(key)) $(`#${id}`).value=ctx[key] ?? '';
  $('#f-symptoms').value=(ctx.symptoms || []).join(', ');
  $('#f-absent').value=(ctx.absent_symptoms||[]).join(', ');
  $('#f-unknown').value=(ctx.uncertain_symptoms||[]).join(', ');
  $('#f-soil').checked=!!ctx.soil_test;
}
function fillZones(selected='') {
  if(!farmOptions) return;
  const province=$('#f-province').value;
  const zones=farmOptions.zones.filter(z=>!province || z.provinces.includes(province));
  $('#f-zone').innerHTML='<option value="">All zones in province</option>'+zones.map(z=>`<option>${esc(z.name)}</option>`).join('');
  $('#f-zone').value=selected;
}
$('#f-province').addEventListener('change',()=>{fillZones();$('#f-district').value='';});
$('#f-crop').addEventListener('change',()=>{
  for(const id of ['f-variety','f-stage','f-part','f-symptoms','f-absent','f-unknown','f-onset','f-problem','f-resistance']) $(`#${id}`).value='';
});
async function saveFarm() {
  const context=farmContext();
  const result=await api(farmSession?'/api/context':'/api/session',farmSession?{session_id:farmSession,context}:{context});
  farmSession=result.session_id;retainFarmId(farmSession);fillFarm(result.context);
  $('#farm-save-status').textContent='Farm context saved locally.';
  return result;
}
$('#farm-profile').addEventListener('submit',async e=>{
  e.preventDefault();if(farmBusy)return;
  try{await saveFarm();}catch(err){$('#farm-save-status').textContent=err.message;}
});
function candidateHTML(c,intent) {
  const refs=(c.evidence_ids||[]).map(id=>`<button type="button" class="cite" data-e="${esc(id)}">${esc(id)}</button>`).join('');
  const criteria=(c.criteria||[]).map(x=>`<li>${esc(x.name)}: ${esc(x.state)}${x.value?` · ${esc(x.value)}`:''}</li>`).join('');
  const limits=(c.limitations||[]).map(x=>`<li>${esc(x)}</li>`).join('');
  const choose=intent==='crops'?`<button type="button" class="use-candidate" data-crop="${esc(c.name)}">Explore this crop's varieties</button>`:
    intent==='varieties'?`<button type="button" class="use-candidate" data-variety="${esc(c.name)}">Choose this variety</button>`:
    intent==='diagnose'?`<button type="button" class="use-candidate" data-problem="${esc(c.name)}">View management information for this possibility</button>`:'';
  return `<article class="decision-card"><span class="state">${esc(c.state.replaceAll('_',' '))}</span><h3>${esc(c.name)}</h3><p>${esc(c.reason)} ${refs}</p>
    <details><summary>Why this result? · ${esc(c.rule)}</summary>${criteria?`<ul>${criteria}</ul>`:''}${limits?`<ul class="limits">${limits}</ul>`:''}</details>${choose}</article>`;
}
function groupHTML(label,rows) {
  if(!rows?.length)return '';
  return `<details class="decision-group"><summary>${esc(label)} (${rows.length})</summary>${rows.map(c=>`<article class="decision-card ${esc(c.state)}"><b>${esc(c.name)}</b><p>${esc(c.reason)}</p>${(c.evidence_ids||[]).map(i=>`<button type="button" class="cite" data-e="${esc(i)}">${esc(i)}</button>`).join('')}</article>`).join('')}</details>`;
}
function decisionHTML(r) {
  const follow=(r.follow_up||[]).map(q=>`<li>${esc(q)}</li>`).join('');
  const gaps=(r.gaps||[]).map(q=>`<li>${esc(q)}</li>`).join('');
  const explanation=r.explanation?.status!=='not_requested'?`<details class="decision-group"><summary>Explanation · ${esc(r.explanation.status.replaceAll('_',' '))}</summary><p class="answer-text">${answerHTML(r.explanation.text,new Set(r.evidence.map(e=>e.id)))}</p><p class="meta">${esc(r.explanation.validation||r.explanation.detail||'')}</p></details>`:'';
  return `<div class="decision-heading"><h2>${esc(({crops:'Crop candidates',varieties:'Variety candidates',diagnose:'Symptom investigation',management:'Management information',treatment:'Treatment evidence check'})[r.intent]||'Source-backed information')}</h2><span class="coverage">${esc(r.status.replaceAll('_',' '))}</span></div>
    <p class="count">${r.candidates.length} result(s) · ${r.evidence.length} evidence item(s). Farm observations are user-provided; these results do not establish universal suitability or a confirmed diagnosis.</p>
    ${follow?`<div class="follow-up"><h3>Help narrow the answer</h3><ul>${follow}</ul><p>Answer in the box above or update the farm context.</p></div>`:''}
    ${r.localized_summary?`<p>${esc(r.localized_summary)}</p>`:''}
    <div class="decision-cards">${r.candidates.map(c=>candidateHTML(c,r.intent)).join('')}</div>
    ${groupHTML('Why alternatives were excluded',r.excluded)}${groupHTML('Unknown or unassessed',r.unknown)}${groupHTML('Conflicting evidence',r.conflicts)}
    ${gaps?`<div class="gaps"><h3>Evidence limits</h3><ul>${gaps}</ul></div>`:''}${explanation}
    <details class="decision-group"><summary>Sources and recorded facts (${r.evidence.length})</summary>${r.evidence.map(e=>evidenceHTML(e).replace('id="ev-','id="farm-ev-')+`<p class="source-detail">${e.url?`<a href="${esc(e.url)}" target="_blank" rel="noopener noreferrer">Open original source</a> · `:''}${esc(e.edition||'')}${e.checked_on?` · checked ${esc(e.checked_on)}`:''}</p>`).join('')}</details>
    <details class="decision-group"><summary>Technical reasoning trace</summary>
      <ol class="reasoning-path"><li>User-supplied farm context</li><li>Scoped graph evidence</li><li>Explicit application criteria</li><li>Candidate / excluded / unknown / conflicting</li></ol>
      ${(r.sparql_queries||[]).map(q=>`<details><summary>SPARQL symptom query</summary><pre>${esc(q)}</pre></details>`).join('')}
      ${r.rules.map(rule=>`<p><b>${esc(rule.id)}</b> ${esc(rule.description)} <small>(${esc(rule.kind)})</small></p>`).join('')}
      <p><a href="/api/session/${encodeURIComponent(r.session_id)}/trace/${r.turn_id}">Download this decision as RDF/Turtle</a></p>
      <details><summary>Context snapshot</summary><pre>${esc(JSON.stringify(r.context,null,2))}</pre></details>
      ${r.explanation?.raw_model_output?`<details><summary>Actual model output for audit</summary><pre>${esc(r.explanation.raw_model_output)}</pre></details>`:''}
    </details>`;
}
async function refreshFarmHistory() {
  if(!farmSession)return;
  const h=await api(`/api/session/${encodeURIComponent(farmSession)}/history`);
  $('#farm-history').innerHTML=h.turns.map(t=>`<p><b>${esc(t.question)}</b><br><small>${esc(t.result.intent)} · ${esc(t.result.status)}</small></p>`).join('')||'<p>No questions yet.</p>';
}
async function farmAsk(question) {
  if(farmBusy||!question.trim())return;
  farmBusy=true;$('#farm-ask-btn').disabled=true;$('#farm-reset').disabled=true;
  const out=$('#farm-result');loading(out,'Checking your context, graph evidence and decision rules…');
  try {
    await saveFarm();const requestSession=farmSession;
    const r=await api('/api/ask',{question,mode:'grounded',session_id:farmSession,generate_explanation:$('#farm-ai').checked});
    if(requestSession!==farmSession)return;
    fillFarm(r.context);out.innerHTML=decisionHTML(r);await refreshFarmHistory();
  } catch(err){showError(out,err);}
  finally{farmBusy=false;$('#farm-ask-btn').disabled=false;$('#farm-reset').disabled=false;}
}
$('#farm-ask').addEventListener('submit',e=>{e.preventDefault();farmAsk($('#farm-q').value.trim());});
document.querySelectorAll('[data-farm-question]').forEach(b=>b.addEventListener('click',()=>{$('#farm-q').value=b.dataset.farmQuestion;farmAsk(b.dataset.farmQuestion);}));
$('#farm-result').addEventListener('click',async e=>{
  const b=e.target.closest('.use-candidate');if(!b||farmBusy)return;
  if(b.dataset.crop){$('#f-crop').value=b.dataset.crop;$('#f-crop').dispatchEvent(new Event('change'));farmAsk('Which varieties match my farm?');}
  else if(b.dataset.variety){$('#f-variety').value=b.dataset.variety;try{await saveFarm();$('#farm-q').value='';$('#farm-save-status').textContent='Variety saved. Describe any observed symptoms to continue.';}catch(err){$('#farm-save-status').textContent=err.message;}}
  else if(b.dataset.problem){$('#f-problem').value=b.dataset.problem;farmAsk('What management information is available?');}
});
$('#farm-reset').addEventListener('click',async()=>{
  if(farmBusy)return;
  try {if(farmSession){const r=await fetch(`/api/session/${encodeURIComponent(farmSession)}`,{method:'DELETE'});if(!r.ok&&r.status!==404)throw new Error('Could not reset the local session.');}
    farmSession=null;retainFarmId(null);$('#farm-profile').reset();$('#f-date').value=farmOptions?.today||'';fillZones();
    $('#farm-result').innerHTML='<p class="count">Session cleared. Start a new farm context.</p>';$('#farm-history').innerHTML='';$('#farm-save-status').textContent='Session and its local history removed.';
  }catch(err){$('#farm-save-status').textContent=err.message;}
});
(async function initFarm(){
  try {farmOptions=await api('/api/options');fillZones();$('#f-date').value=farmOptions.today;
    farmSession=savedFarmId();if(farmSession){
      try{const h=await api(`/api/session/${encodeURIComponent(farmSession)}/history`);fillFarm(h.context);$('#farm-save-status').textContent='Saved local farm session restored.';
        const last=h.turns.at(-1);if(last)$('#farm-result').innerHTML=decisionHTML({...last.result,session_id:farmSession,turn_id:last.turn_id});await refreshFarmHistory();
      }catch{farmSession=null;retainFarmId(null);}
    }
    const hash=location.hash.slice(1);if(!hash||hash==='farm')show('farm');
  }catch(err){$('#farm-save-status').textContent='Farm context is unavailable: '+err.message;}
})();
