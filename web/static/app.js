// Kisan Zindabad web client – talks to web/server.py
const $ = (s, el = document) => el.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const KIND = { explicit: "Stored fact", inferred: "Inferred by a rule", predicted: "Prediction, not verified", "source-text": "Source passage" };
const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];

async function api(path, body) {
  const res = await fetch(path, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {});
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || `Request failed (${res.status})`);
  return data;
}
function loading(el, text) {
  el.innerHTML = "";
  const n = $("#tpl-loading").content.cloneNode(true);
  if (text) $(".loading-text", n).textContent = text;
  el.appendChild(n);
}
function showError(el, err) {
  el.innerHTML = `<div class="error"><b>The answer could not be produced.</b><br>${esc(err.message)}</div>`;
}

// ---------------------------------------------------------------- tabs
function show(view) {
  window.researchLab?.viewChanged(view);
  document.querySelectorAll(".tabs button").forEach(b => {
    const selected = b.dataset.view === view;
    b.setAttribute("aria-selected", String(selected)); b.tabIndex = selected ? 0 : -1;
    b.id = `tab-${b.dataset.view}`; b.setAttribute("aria-controls", `view-${b.dataset.view}`);
  });
  document.querySelectorAll(".view").forEach(v => {v.hidden = v.id !== `view-${view}`; v.setAttribute("aria-labelledby", v.id.replace("view-", "tab-"));});
  history.replaceState(null, "", `#${view}`);
  if (view === "graph") loadGraph();
}
document.querySelectorAll(".tabs button").forEach(b => b.addEventListener("click", () => show(b.dataset.view)));

document.querySelector('.tabs').addEventListener('keydown', event => {
  const tabs = [...document.querySelectorAll('.tabs button')];
  const index = tabs.indexOf(document.activeElement);
  if (index < 0 || !['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','Home','End'].includes(event.key)) return;
  event.preventDefault();
  const next = event.key === 'Home' ? 0 : event.key === 'End' ? tabs.length - 1 : (index + (['ArrowRight','ArrowDown'].includes(event.key) ? 1 : -1) + tabs.length) % tabs.length;
  tabs[next].focus(); show(tabs[next].dataset.view);
});
window.addEventListener('hashchange', () => {const view = location.hash.slice(1); if (['farm','ask','compare','planner','graph'].includes(view)) show(view);});

// ---------------------------------------------------------------- rendering
function answerHTML(text, evidenceIds) {
  // [E3] -> yellow citation chips that jump to the evidence card
  return esc(text).replace(/\[(E\d+)\]/g, (_, id) =>
    `<button class="cite${evidenceIds.has(id) ? "" : " missing"}" data-e="${id}" title="Show evidence ${id}">${id}</button>`);
}
function evidenceHTML(e) {
  const triples = (e.triples || []).map(t => `${short(t[0])}  ${short(t[1])}  ${short(t[2])}${t[3] === "inferred" ? `   ⟵ ${t[4]}` : ""}`).join("\n");
  return `<article class="ev ${esc(e.kind)}" id="ev-${esc(e.id)}" data-evidence-id="${esc(e.id)}">
    <div class="ev-head"><span class="ev-id">${esc(e.id)}</span><span class="ev-kind">${KIND[e.kind] || esc(e.kind)}</span></div>
    <div class="ev-text">${esc(e.statement)}</div>
    ${e.source ? `<div class="ev-src">Source: ${esc(e.source)}${e.locator ? `, ${esc(e.locator)}` : ""}</div>` : ""}
    ${e.rule ? `<div class="ev-rule">Rule: ${esc(e.rule)}</div>` : ""}
    ${triples ? `<details><summary>Triples</summary><div class="triples">${esc(triples).replace(/\n/g, "<br>")}</div></details>` : ""}
  </article>`;
}
function short(x) {
  return String(x).replace("https://w3id.org/kisan-zindabad/ontology/", "kz:").replace("https://w3id.org/kisan-zindabad/resource/", "res:")
    .replace("http://www.w3.org/2002/07/owl#", "owl:").replace("http://www.w3.org/2000/01/rdf-schema#", "rdfs:");
}
function legend(evidence) {
  const kinds = [...new Set(evidence.map(e => e.kind))];
  const col = { explicit: "--k-explicit", inferred: "--k-inferred", predicted: "--k-predicted", "source-text": "--k-text" };
  return `<div class="legend">${kinds.map(k => `<span><i style="background:var(${col[k]})"></i>${KIND[k] || k}</span>`).join("")}</div>`;
}
function groundedHTML(a, { tech = true } = {}) {
  const ids = new Set(a.evidence.map(e => e.id));
  const NAMES = { Crop: "Crop", SeedVariety: "Variety", AgroEcologicalZone: "Zone", Province: "Province", Disease: "Disease", Pest: "Pest", Symptom: "Symptom", Pathogen: "Pathogen", Organization: "Breeder", date: "Date", month: "Month" };
  const links = Object.entries(a.links || {}).map(([k, v]) => `<span><b>${esc(NAMES[k] || k)}</b>${esc([].concat(v).join(", "))}</span>`).join("");
  const gaps = a.gaps?.length ? `<div class="gaps"><h3>Not in the knowledge graph</h3><ul>${a.gaps.map(g => `<li>${esc(g)}</li>`).join("")}</ul></div>` : "";
  const side = a.side_notes?.length ? `<details class="side"><summary>${a.side_notes.length} unvalidated archive records mention this (shown for context, not used in the answer)</summary><ul>${a.side_notes.map(n => `<li>${esc(n.locator)} · ${esc(n.flags || n.status)}: ${esc(n.text)}</li>`).join("")}</ul></details>` : "";
  const techHTML = tech ? `<details class="tech"><summary>Queries run (${a.queries.length})</summary>${a.queries.map(q => `<pre>${esc(q.sparql)}</pre>`).join("")}</details>
    ${a.prompt ? `<details class="tech"><summary>Exact prompt sent to the language model</summary><pre>${esc(a.prompt)}</pre></details>` : ""}` : "";
  return `<div class="answer-grid">
    <div class="answer">
      <h2>Answer</h2>
      <div class="answer-text${a.sufficient ? "" : " refused"}">${answerHTML(a.answer, ids)}</div>
      <div class="meta"><span>Model: ${esc(a.model)}</span><span>${a.seconds}s</span><span>${a.evidence.length} evidence items, ${a.cited.length} cited</span><span>Coverage: ${esc(a.coverage || "unknown")}</span></div>
      ${a.generation_note ? `<p class="gaps">${esc(a.generation_note)}</p>` : ""}
      ${links ? `<div class="linked">${links}</div>` : ""}
      ${gaps}${side}${techHTML}
    </div>
    <div class="evidence-col">
      <h2>Evidence from the graph</h2>
      ${a.evidence.length ? legend(a.evidence) + a.evidence.map(evidenceHTML).join("") : `<p class="count">No graph facts matched this question.</p>`}
    </div>
  </div>`;
}
document.addEventListener("click", ev => {
  const b = ev.target.closest(".cite");
  if (!b) return;
  const card = b.closest('.view')?.querySelector(`[data-evidence-id="${b.dataset.e}"]`);
  if (!card) return;
  for (let parent = card.parentElement; parent; parent = parent.parentElement) {
    if (parent.tagName === 'DETAILS') parent.open = true;
  }
  card.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "center" });
  card.classList.add("flash");
  setTimeout(() => card.classList.remove("flash"), 1400);
});

// ---------------------------------------------------------------- ask
async function ask(question) {
  const out = $("#ask-result");
  const btn = $("#ask-btn");
  btn.disabled = true;
  document.body.classList.add("asked");
  loading(out, "Searching the graph and writing the answer… (a local model can take 30–60 s)");
  out.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "start" });
  try {
    const a = await api("/api/ask", { question, mode: "grounded" });
    out.innerHTML = groundedHTML(a);
  } catch (e) { showError(out, e); }
  btn.disabled = false;
}
$("#ask-form").addEventListener("submit", e => { e.preventDefault(); const q = $("#q").value.trim(); if (q) ask(q); });
$("#q").addEventListener("keydown", e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); $("#ask-form").requestSubmit(); } });

// ---------------------------------------------------------------- compare
$("#cmp-form").addEventListener("submit", async e => {
  e.preventDefault();
  const q = $("#cq").value.trim();
  if (!q) return;
  const button = $("#cmp-btn");
  if(button.disabled)return;button.disabled=true;
  const out = $("#cmp-result");
  out.innerHTML = `<div class="compare-grid"><div class="cmp-col cmp-plain"><h3>Language model alone</h3><p class="sub">No graph, no sources</p><div id="cmp-a"></div></div>
    <div class="cmp-col cmp-grounded"><h3>Language model with the knowledge graph</h3><p class="sub">Retrieved evidence and checked citation IDs</p><div id="cmp-b"></div></div></div>`;
  loading($("#cmp-a"), "Asking the model…");
  loading($("#cmp-b"), "Waiting for the first answer…");
  try {
    const a = await api("/api/ask", { question: q, mode: "llm_only" });
    $("#cmp-a").innerHTML = `<div class="answer-text">${esc(a.answer)}</div><div class="meta"><span>Model: ${esc(a.model)}</span><span>${a.seconds}s</span><span>no evidence</span></div>`;
  } catch (err) { showError($("#cmp-a"), err); }
  loading($("#cmp-b"), "Searching the graph and writing the answer…");
  try {
    const b = await api("/api/ask", { question: q, mode: "grounded" });
    $("#cmp-b").innerHTML = groundedHTML(b, { tech: false }).replace('class="answer-grid"', 'class="answer-grid" style="grid-template-columns:1fr;gap:20px"');
  } catch (err) { showError($("#cmp-b"), err); }
  button.disabled=false;
});

// ---------------------------------------------------------------- planner
const ord = (m, d) => [31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31].slice(0, m - 1).reduce((s, x) => s + x, 0) + d;
function parseWindow(statement) {
  const m = statement.match(/^Sowing window for (.+?) in (.+?)(?: \(zone in (.+?)\))?: (all year|(\d+) (\w+) to (\d+) (\w+))(.*)$/);
  if (!m) return null;
  const [, crop, zone, prov, when, d1, m1, d2, m2, rest] = m;
  const w = { crop, zone, prov, when, rest: rest.replace(/^\.\s*|\.$/g, "").replace(/^;\s*/, "") };
  if (when !== "all year") { w.s = ord(MONTHS.indexOf(m1) + 1, +d1); w.e = ord(MONTHS.indexOf(m2) + 1, +d2); }
  return w;
}
function barHTML(w, today) {
  const pct = x => (x / 366 * 100).toFixed(2);
  let spans = "";
  if (w.when === "all year") spans = `<span style="left:0;width:100%"></span>`;
  else if (w.s <= w.e) spans = `<span style="left:${pct(w.s)}%;width:${pct(w.e - w.s + 1)}%"></span>`;
  else spans = `<span style="left:${pct(w.s)}%;width:${pct(366 - w.s)}%"></span><span style="left:0;width:${pct(w.e)}%"></span>`;
  return `<div class="bar" aria-hidden="true">${spans}<em style="left:${pct(today)}%"></em></div>
    <div class="months" aria-hidden="true">${MONTHS.map(m => `<span>${m[0]}</span>`).join("")}</div>`;
}
$("#plan-form").addEventListener("submit", async e => {
  e.preventDefault();
  const v = $("#p-date").value;
  if (!v) return;
  const [, mm, dd] = v.split("-").map(Number);
  const out = $("#plan-result");
  loading(out, "Reading the crop calendar…");
  try {
    const r = await api("/api/sowing", { month: mm, day: dd, province: $("#p-prov").value || null, crop: $("#p-crop").value || null });
    const wins = r.evidence.map(e => ({ e, w: parseWindow(e.statement) })).filter(x => x.w);
    const today = ord(mm, dd);
    const where = $("#p-prov").value || "Pakistan";
    if (!wins.length) {
      out.innerHTML = `<p class="count">No crop-calendar sowing window covers ${dd} ${MONTHS[mm - 1]} in ${esc(where)}${$("#p-crop").value ? ` for ${esc($("#p-crop").value)}` : ""}. Try another date or remove a filter.</p>`;
      return;
    }
    const crops = new Set(wins.map(x => x.w.crop));
    out.innerHTML = `<p class="count"><b>${crops.size}</b>crops have a sowing window on ${dd} ${MONTHS[mm - 1]} in ${esc(where)}, across ${wins.length} zone windows. The yellow tick marks your date.</p>
      <div class="windows">${wins.map(({ e, w }) => `<article class="win">
        <h3>${esc(w.crop)}</h3><div class="zone">${esc(w.zone)}${w.prov ? `, ${esc(w.prov)}` : ""}</div>
        <div class="when">${esc(w.when === "all year" ? "All year" : w.when)}</div>
        ${barHTML(w, today)}
        ${w.rest ? `<div class="extra">${esc(w.rest.charAt(0).toUpperCase() + w.rest.slice(1))}</div>` : ""}
        <div class="extra">Source: ${esc(e.source)}, ${esc(e.locator)}</div></article>`).join("")}</div>`;
  } catch (err) { showError(out, err); }
});

// ---------------------------------------------------------------- graph page
let graphLoaded = false;
async function loadGraph() {
  if (graphLoaded) return;
  const out = $("#graph-out");
  loading(out, "Counting…");
  try {
    const g = await api("/api/graph");
    graphLoaded = true;
    out.innerHTML = window.researchLab.renderOverview(g);
  } catch (err) { graphLoaded = false; showError(out, err); }
}

// ---------------------------------------------------------------- start
const initialResearchView = location.hash.slice(1);
show(['farm','ask','compare','planner','graph'].includes(initialResearchView) ? initialResearchView : 'graph');
(async function init() {
  try {
    const h = await api("/api/health");
    const st = $("#status");
    st.textContent = h.llm_status?.ready === false ? `Graph ready · ${h.llm_status.detail}` : `Graph ready · ${h.llm}`;
    st.classList.add(h.llm_status?.ready === false ? "bad" : "ok");
  } catch (e) {
    const st = $("#status");
    st.textContent = "Server not reachable";
    st.classList.add("bad");
  }
  try {
    const ex = await api("/api/examples");
    $("#examples").innerHTML = ex.map(q => `<button type="button">${esc(q)}</button>`).join("");
    $("#examples").addEventListener("click", e => { const b = e.target.closest("button"); if (b) { $("#q").value = b.textContent; ask(b.textContent); } });
  } catch {}
  try {
    const o = await api("/api/options");
    if(o.today)$("#p-date").value=o.today;
    $("#p-prov").insertAdjacentHTML("beforeend", o.provinces.map(p => `<option>${esc(p)}</option>`).join(""));
    $("#p-crop").insertAdjacentHTML("beforeend", o.crops.map(p => `<option>${esc(p)}</option>`).join(""));
  } catch {}
  // shareable links: ?q=... asks a question, ?compare=... compares, #planner?date=2026-06-07 runs the planner
  const params = new URLSearchParams(location.search);
  if (params.get("q")) { show("ask"); $("#q").value = params.get("q"); ask(params.get("q")); }
  if (params.get("compare")) { show("compare"); $("#cq").value = params.get("compare"); $("#cmp-form").requestSubmit(); }
  if (params.get("date")) { show("planner"); $("#p-date").value = params.get("date"); if (params.get("province")) $("#p-prov").value = params.get("province"); $("#plan-form").requestSubmit(); }
})();
