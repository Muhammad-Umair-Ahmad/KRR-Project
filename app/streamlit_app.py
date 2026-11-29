"""Kisan Zindabad web app.   Run:  streamlit run app/streamlit_app.py"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd
import streamlit as st

from kisan.qa.pipeline import KisanQA

st.set_page_config(page_title="Kisan Zindabad", page_icon="🌾", layout="wide")


@st.cache_resource(show_spinner="Loading knowledge graph (explicit + inferred) ...")
def get_qa():
    return KisanQA()


qa = get_qa()
KIND_COLOUR = {"explicit": "#1b7f3b", "inferred": "#1f5fbf", "predicted": "#b36b00", "source-text": "#555555"}

st.title("🌾 Kisan Zindabad")
st.caption("Knowledge-graph grounded agriculture advisor for Pakistan · AI-3001 KRR · team krr-06")
with st.sidebar:
    st.subheader("Settings")
    mode = st.radio("Answer mode", ["KG-grounded", "LLM only", "Compare both"], index=0)
    st.write(f"**LLM:** `{qa.llm.name}`")
    s = qa.kg.stats()
    st.write(f"**Graph:** {s['explicit_triples']:,} explicit + {s['inferred_triples']:,} inferred triples")
    st.markdown("**Legend**  \n🟩 explicit fact (stored)  \n🟦 inferred fact (rule)  \n🟧 predicted link (TransE, not verified)"
                "  \n⬜ source passage  \n✍️ generated text = the LLM answer")
    st.subheader("Try")
    examples = ["Which crops can be sown on June 7 in Punjab?",
                "Who bred cotton variety CRIS-467 and which disease is it resistant to?",
                "My wheat has yellow stripes on the leaves. What disease is it?",
                "Which fungicide should I spray on wheat for yellow rust and what dose?",
                "In which province is potato variety Cerata listed?"]
    for ex in examples:
        if st.button(ex, width="stretch"):
            st.session_state["q"] = ex

# The connected workflow stores only this browser session's opaque ID in session_state.
from kisan.advisory.service import AdvisoryService

@st.cache_resource
def get_farm_service():
    return AdvisoryService(qa)

with st.sidebar:
    farm_mode = st.checkbox('Connected farm workflow', value=False)
    if farm_mode:
        service = get_farm_service()
        if 'farm_session_id' not in st.session_state:
            st.session_state['farm_session_id'] = service.create()['session_id']
        sid = st.session_state['farm_session_id']
        context, _ = service.store.get(sid)
        with st.form('farm_context_form'):
            province = st.selectbox('Farm province', ['', 'Punjab', 'Sindh'], index=['','Punjab','Sindh'].index(context.province) if context.province in ['','Punjab','Sindh'] else 0)
            crop = st.selectbox('Farm crop', ['', 'Wheat', 'Rice', 'Cotton'], index=['','Wheat','Rice','Cotton'].index(context.crop) if context.crop in ['','Wheat','Rice','Cotton'] else 0)
            plan_date = st.text_input('Planning date (YYYY-MM-DD)', value=context.date)
            irrigation = st.selectbox('Water supply', ['unknown','irrigated','rainfed'], index=['unknown','irrigated','rainfed'].index(context.irrigation))
            symptoms = st.text_input('Observed symptoms, comma-separated', value=', '.join(context.symptoms))
            stage = st.text_input('Growth stage', value=context.stage)
            problem = st.text_input('Problem being investigated', value=context.problem)
            if st.form_submit_button('Save farm context'):
                try:
                    service.update(sid,dict(province=province,crop=crop,date=plan_date,irrigation=irrigation,symptoms=[s.strip() for s in symptoms.split(',') if s.strip()],stage=stage,problem=problem))
                    st.success('Farm context saved locally.')
                except ValueError as exc:
                    st.error(str(exc))
        if st.button('Reset connected session'):
            service.store.delete(sid)
            st.session_state['farm_session_id']=service.create()['session_id']
            st.rerun()
        st.caption('User observations stay separate from source facts. Decision scope: wheat, rice and cotton in Punjab and Sindh.')

q = st.text_input("Ask a farming question", value=st.session_state.get("q", ""),
                  placeholder="e.g. When should I sow mustard in Sindh?")


def show_grounded(ans):
    st.markdown("#### ✍️ Answer (generated text)")
    if not ans.sufficient:
        st.warning(ans.answer)
    else:
        st.success(ans.answer)
    st.caption(f"model: {ans.model} · {ans.seconds}s · cited: {', '.join(ans.cited) or 'none'}")
    c1, c2 = st.columns(2)
    c1.markdown(f"**Linked entities:** {ans.links or '—'}")
    c2.markdown(f"**Intents:** {', '.join(ans.intents) or '—'}")
    if ans.evidence:
        st.markdown("#### Retrieved graph evidence")
        for e in ans.evidence:
            col = KIND_COLOUR.get(e["kind"], "#555")
            rule = f"<br><small>rule: {e['rule']}</small>" if e["rule"] else ""
            st.markdown(f"<div style='border-left:6px solid {col};padding:4px 10px;margin:4px 0'>"
                        f"<b>[{e['id']}] {e['kind'].upper()}</b> {e['statement']}<br>"
                        f"<small>source: {e['source']} {e['locator']}</small>{rule}</div>", unsafe_allow_html=True)
        with st.expander("Triples behind the evidence (s, p, o, explicit/inferred, rule)"):
            rows = [{"evidence": e["id"], "s": t[0].rsplit('/', 1)[-1], "p": t[1].rsplit('/', 1)[-1],
                     "o": t[2].rsplit('/', 1)[-1], "kind": t[3], "rule": t[4]} for e in ans.evidence for t in e["triples"]]
            st.dataframe(pd.DataFrame(rows), width="stretch")
    if ans.gaps:
        st.markdown("#### Not in the graph (insufficient evidence)")
        for g in ans.gaps:
            st.markdown(f"- {g}")
    if ans.side_notes:
        with st.expander("Unvalidated Q&A archive records (context only — NOT used for the answer)"):
            for n in ans.side_notes:
                st.markdown(f"- `{n['locator']}` [{n['status']}; {n['flags']}] {n['text']}")
    with st.expander("SPARQL / retrieval steps actually executed"):
        for qq in ans.queries:
            st.code(qq["sparql"], language="sparql")
    if ans.prompt:
        with st.expander("Exact prompt sent to the LLM"):
            st.code(ans.prompt)


if q and farm_mode:
    result = get_farm_service().ask(st.session_state['farm_session_id'], q)
    st.markdown('### Farm decision')
    st.write(result['answer'])
    for label in ['candidates','excluded','unknown','conflicts']:
        if result[label]:
            with st.expander(label.title() + f" ({len(result[label])})", expanded=label=='candidates'):
                st.dataframe(pd.DataFrame(result[label]), width='stretch')
    with st.expander('Recorded sources'):
        for e in result['evidence']:
            st.write(f"[{e['id']}] {e['statement']} — {e['source']} ({e['locator']})")
    st.download_button('Download decision RDF',result['trace_ttl'],file_name='farm-decision.ttl',mime='text/turtle')
elif q:
    if mode == "KG-grounded":
        show_grounded(qa.ask(q, "grounded"))
    elif mode == "LLM only":
        a = qa.ask(q, "llm_only")
        st.markdown("#### ✍️ Answer (LLM only — no graph evidence)")
        st.info(a.answer)
    else:
        left, right = st.columns(2)
        with left:
            st.markdown("### LLM only")
            st.info(qa.ask(q, "llm_only").answer)
        with right:
            st.markdown("### LLM + knowledge graph")
            show_grounded(qa.ask(q, "grounded"))
