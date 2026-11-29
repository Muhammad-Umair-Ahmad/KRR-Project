"""Explainability examples (brief section 5): question, retrieved facts / reasoning path, answer, evidence,
with EXPLICIT knowledge, INFERRED knowledge (rule + premises), PREDICTED links and GENERATED text separated.

Output: results/explainability/<model>/explainability.md and .json
"""
from __future__ import annotations

import json
import re

from kisan.common import RESULTS
from kisan.qa.pipeline import KisanQA
from kisan.reasoning.symbolic import RULE_TEXT, load_reasoner

QUESTIONS = [
    "My wheat leaves show yellow stripes. Which disease could it be and what organism causes it?",
    "Who bred the cotton variety CRIS-467 and which disease is it reported to be resistant to?",
    "In which province is potato variety Cerata listed?",
    "Which registered fungicide should I spray on wheat for yellow rust in Pakistan, and at what dose per acre?",
]


def short(x: str) -> str:
    x = str(x)
    for pre, rep in (("https://w3id.org/kisan-zindabad/ontology/", "kz:"), ("https://w3id.org/kisan-zindabad/resource/", "res:"),
                     ("http://www.w3.org/2002/07/owl#", "owl:"), ("http://www.w3.org/2000/01/rdf-schema#", "rdfs:"),
                     ("http://www.w3.org/1999/02/22-rdf-syntax-ns#", "rdf:")):
        x = x.replace(pre, rep)
    return x


def run(config_path: str | None = None) -> None:
    qa = KisanQA(config_path)
    reasoner = load_reasoner()
    out = RESULTS / "explainability" / re.sub(r"[^\w.-]+", "_", qa.llm.name)
    out.mkdir(parents=True, exist_ok=True)
    md, js = [f"# Explainability examples (model: `{qa.llm.name}`)", ""], []
    for n, q in enumerate(QUESTIONS, 1):
        a = qa.ask(q, "grounded")
        explicit = [e for e in a.evidence if e["kind"] == "explicit"]
        inferred = [e for e in a.evidence if e["kind"] == "inferred"]
        predicted = [e for e in a.evidence if e["kind"] == "predicted"]
        md += [f"## Example {n}", "", f"**Question:** {q}", "",
               f"**Linked entities:** {a.links}  ", f"**Retrieval templates:** {', '.join(x['template'] for x in a.queries)}", "",
               "### Explicit knowledge (stored in the graph)"]
        md += [f"- [{e['id']}] {e['statement']} — *{e['source']} {e['locator']}*" for e in explicit] or ["- (none)"]
        md += ["", "### Inferred knowledge (derived by rules; not stored)"]
        paths = []
        for e in inferred:
            md.append(f"- [{e['id']}] {e['statement']}")
            for s, p, o, kind, rule in e["triples"]:
                if kind != "inferred":
                    continue
                from rdflib import Literal, URIRef
                t = (URIRef(s), URIRef(p), URIRef(o) if o.startswith("http") else Literal(o))
                prem = reasoner.premises(t)
                md.append(f"  - inferred `{short(s)} {short(p)} {short(o)}` by **{rule}** ({RULE_TEXT.get(rule, '')})")
                for ps in prem:
                    md.append(f"    - premise: `{short(ps[0])} {short(ps[1])} {short(ps[2])}`")
                paths.append({"triple": [s, p, o], "rule": rule, "premises": [[str(x) for x in ps] for ps in prem]})
        if not inferred:
            md.append("- (none)")
        md += ["", "### Predicted links (TransE, NOT confirmed facts)"]
        md += [f"- [{e['id']}] {e['statement']}" for e in predicted] or ["- (none)"]
        if a.gaps:
            md += ["", "### Missing from the graph (insufficient evidence)"] + [f"- {g}" for g in a.gaps]
        heading = "LLM-generated answer" if a.model == qa.llm.name and qa.llm.backend != "offline" else "Evidence template or deterministic refusal"
        md += ["", f"### {heading}", "", f"Actual answer model: `{a.model}`", "", "> " + a.answer.replace("\n", "\n> "), "",
               f"Citations in the displayed answer: {', '.join(a.cited) or 'none'}", ""]
        js.append({"question": q, "answer": a.answer, "model": a.model, "explicit": explicit, "inferred": inferred,
                   "reasoning_paths": paths, "predicted": predicted, "gaps": a.gaps,
                   "raw_llm_answer": a.raw_llm_answer, "final_llm_answer": a.final_llm_answer,
                   "generation_note": a.generation_note, "coverage": a.coverage})
    (out / "explainability.md").write_text("\n".join(md), encoding="utf-8")
    (out / "explainability.json").write_text(json.dumps(js, indent=2, ensure_ascii=False))
    print(f"written {out / 'explainability.md'}")


if __name__ == "__main__":
    run()
