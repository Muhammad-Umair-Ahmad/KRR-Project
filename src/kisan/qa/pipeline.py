"""End-to-end QA pipeline.

KG-grounded:  question -> entity linking -> SPARQL retrieval + inferred facts (+ labelled predictions)
              -> evidence context -> LLM -> answer with [E#] citations + evidence table
LLM-only:     question -> LLM (same model, same settings) -> answer (no evidence)
"""
from __future__ import annotations

import re
import time
from dataclasses import asdict, dataclass, field

from kisan.qa import prompts
from kisan.qa.kg import get_kg
from kisan.qa.llm import LLM, load_config
from kisan.qa.retriever import Retriever


@dataclass
class Answer:
    question: str
    mode: str
    answer: str
    model: str
    sufficient: bool = True
    evidence: list = field(default_factory=list)
    gaps: list = field(default_factory=list)
    side_notes: list = field(default_factory=list)
    links: dict = field(default_factory=dict)
    intents: list = field(default_factory=list)
    queries: list = field(default_factory=list)
    cited: list = field(default_factory=list)
    uncited_or_unknown: list = field(default_factory=list)
    seconds: float = 0.0
    prompt: str = ""
    coverage: str = "complete"  # complete | partial | insufficient | needs_clarification
    generation_note: str = ""
    raw_llm_answer: str = ""
    final_llm_answer: str = ""

    def to_dict(self):
        return asdict(self)


class KisanQA:
    def __init__(self, config_path: str | None = None):
        self.cfg = load_config(config_path)
        self.kg = get_kg()
        self.retriever = Retriever(self.kg)
        self.llm = LLM(self.cfg)

    def ask(self, question: str, mode: str = "grounded") -> Answer:
        t0 = time.time()
        if mode not in {"grounded", "llm_only"}:
            raise ValueError("mode must be grounded or llm_only")
        if mode == "llm_only":
            text = self.llm.chat(prompts.LLM_ONLY_SYSTEM, question)
            return Answer(question, mode, text, self.llm.name, seconds=round(time.time() - t0, 1))
        r = self.retriever.retrieve(question, self.cfg.get("retrieval", {}).get("max_evidence", 40))
        ev = [e.to_dict() for e in r.evidence]
        common = dict(evidence=ev, gaps=r.gaps, side_notes=r.side_notes, links=r.links.to_dict(self.kg),
                      intents=r.intents, queries=r.queries)
        if not r.sufficient:
            searched = ", ".join(f"{k}: {', '.join(v) if isinstance(v, list) else v}" for k, v in common["links"].items()) or "no known entity"
            detail = (f"I searched the graph for [{searched}]"
                      + (f"; missing: {'; '.join(r.gaps)}" if r.gaps else "")
                      + ". Please consult your local agriculture extension office.")
            return Answer(question, mode, prompts.INSUFFICIENT.format(detail=detail), "none (no LLM call: insufficient evidence)",
                          sufficient=False, coverage="needs_clarification" if r.needs_clarification else "insufficient",
                          seconds=round(time.time() - t0, 1), **common)
        user = prompts.GROUNDED_USER.format(question=question, evidence=prompts.format_evidence(r.evidence),
                                            gaps="\n".join(f"- {g}" for g in r.gaps) or "(none)")
        text, raw_text = self.llm.grounded(prompts.GROUNDED_SYSTEM, user, [e.id for e in r.evidence])
        cited = sorted(set(re.findall(r"\[(E\d+)\]", text)), key=lambda x: int(x[1:]))
        known = {e.id for e in r.evidence}
        unknown = [c for c in cited if c not in known]
        note = ""
        model = self.llm.name
        if self.llm.backend != "offline" and (not cited or unknown):
            text = self.llm.chat(prompts.GROUNDED_SYSTEM,
                user + "\n\nYour previous answer had missing or invalid citations. Rewrite it using only the evidence above. "
                "Every factual sentence must end with one or more IDs exactly like [E1]. "
                "Use only these IDs: " + ", ".join(sorted(known)) + ".\nPrevious answer:\n" + raw_text)
            cited = sorted(set(re.findall(r"\[(E\d+)\]", text)), key=lambda x: int(x[1:]))
            unknown = [c for c in cited if c not in known]
        final_llm_text = text
        if self.llm.backend != "offline" and (not cited or unknown):
            # Invalid/missing citations must not be presented as a grounded LLM answer.
            note = f"{model} returned missing or unknown evidence citations; showing retrieved evidence instead."
            text = LLM._offline(user)
            model = "evidence-template (LLM citation check failed)"
            cited = sorted(set(re.findall(r"\[(E\d+)\]", text)), key=lambda x: int(x[1:]))
        if r.gaps:
            text += "\n\nMissing evidence or scope limits: " + "; ".join(r.gaps) + "."
        return Answer(question, mode, text, model, True, cited=cited,
                      uncited_or_unknown=unknown, coverage="partial" if r.gaps else "complete", generation_note=note,
                      raw_llm_answer=raw_text,
                      final_llm_answer=final_llm_text,
                      seconds=round(time.time() - t0, 1), prompt=prompts.GROUNDED_SYSTEM + "\n\n" + user, **common)


def render(a: Answer) -> str:
    """Plain-text rendering for the CLI."""
    out = [f"Q: {a.question}", f"Mode: {a.mode} | model: {a.model} | {a.seconds}s", "", "ANSWER (generated text):", a.answer]
    if a.mode == "grounded":
        out += ["", f"Linked entities: {a.links}", f"Intents: {', '.join(a.intents)}", "", "EVIDENCE:"]
        for e in a.evidence:
            src = f"  <- {e['source']} {e['locator']}".rstrip()
            rule = f"\n        rule: {e['rule']}" if e["rule"] else ""
            out.append(f"  [{e['id']}] {e['kind'].upper():11s} {e['statement']}{src}{rule}")
        if a.gaps:
            out += ["", "GAPS (not in the graph):"] + [f"  - {g}" for g in a.gaps]
        if a.side_notes:
            out += ["", "UNVALIDATED ARCHIVE RECORDS (shown for context only, NOT used for the answer):"]
            out += [f"  - {n['locator']} [{n['status']}; {n['flags']}] {n['text'][:160]}" for n in a.side_notes]
    return "\n".join(out)
