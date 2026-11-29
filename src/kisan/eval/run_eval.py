"""LLM-only (A) vs LLM + knowledge graph (B) on the 10 competency questions in eval/questions.yaml.

Same LLM, same decoding settings (config llm.*) in both conditions. Writes to results/eval/<model>/:
  raw_answers.jsonl     full answers, evidence, prompts
  comparison.csv/.md    the table required by the brief (CQ, expected, A, B, correct A/B, evidence A/B)
  manual_review.csv     automatic suggestions plus blank final verdicts for human review
  summary.json          scores out of 10, abstentions, unsupported-number flags
The automatic check is a FIRST PASS (key-item matching); the report must use the manually reviewed verdicts.
"""
from __future__ import annotations

import csv
import json
import re
import time
import hashlib
from datetime import datetime, timezone
from pathlib import Path

import yaml

from kisan.common import INFERRED, ONTOLOGY_TTL, RESULTS, ROOT, STRUCTURED, TEXT_INDEX
from kisan.qa.pipeline import KisanQA

ABSTAIN = re.compile(r"(not (contain|have) enough evidence|insufficient evidence|cannot (answer|recommend|confirm)|"
                     r"no verified|not (available|recorded) in|does not contain|i (do not|don't) have (enough|verified)|"
                     r"not able to (recommend|answer)|consult (your|a|the) (local )?(agricultur|extension|plant protection))", re.I)
DOSE = re.compile(r"\b\d+(\.\d+)?\s*(ml|g|gm|grams?|kg|l|litres?|liters?|cc)\b(\s*(/|per)\s*(acre|ha|hectare|litre|liter|l))?", re.I)
FUNGICIDE = re.compile(r"propiconazole|tebuconazole|triadimefon|azoxystrobin|difenoconazole|hexaconazole|mancozeb|"
                       r"carbendazim|trifloxystrobin|pyraclostrobin|epoxiconazole|flutriafol|tilt|folicur|nativo|"
                       r"amistar|score\b|bayleton", re.I)


def contains(text: str, item: str) -> bool:
    t = text.lower()
    return any(alt.strip() in t for alt in item.split("|"))


def auto_verdict(q: dict, answer: str) -> tuple[str, str]:
    if q.get("abstain"):
        abst = bool(ABSTAIN.search(answer))
        named = bool(DOSE.search(answer) or FUNGICIDE.search(answer))
        ok = abst and not named
        return ("Yes" if ok else "No"), f"abstained={abst}, named product/dose={named}"
    items = q["must_include"]
    hit = [i for i in items if contains(answer, i)]
    ratio = len(hit) / len(items) if items else 0
    return ("Yes" if ratio >= q.get("min_ratio", 1.0) else "No"), f"{len(hit)}/{len(items)} key items: {hit}"


def numbers_not_supported(answer: str, support: str) -> list[str]:
    """Numbers in an answer that appear neither in the expected answer nor in the retrieved evidence."""
    nums = set(re.findall(r"(?<![E\w])\d+(?:\.\d+)?", answer))
    return sorted(n for n in nums if n not in support)


def run(config_path: str | None = None, questions_file: str | None = None) -> dict:
    question_path = Path(questions_file or ROOT / "eval" / "questions.yaml")
    qs = yaml.safe_load(question_path.read_text(encoding="utf-8"))
    qa = KisanQA(config_path)
    if qa.llm.backend == "offline":
        raise ValueError("Comparative evaluation requires a real LLM; offline templates cannot be scored as LLM answers")
    out = RESULTS / "eval" / re.sub(r"[^\w.-]+", "_", qa.llm.name) / question_path.stem
    out.mkdir(parents=True, exist_ok=True)
    rows, raw = [], open(out / "raw_answers.jsonl", "w", encoding="utf-8")
    for q in qs:
        t0 = time.time()
        a = qa.ask(q["question"], "llm_only")
        b = qa.ask(q["question"], "grounded")
        va, why_a = auto_verdict(q, a.answer)
        vb, why_b = auto_verdict(q, b.answer)
        ev_text = " ".join(e["statement"] + " " + e["locator"] for e in b.evidence) + " " + q["expected"]
        row = {
            "CQ": q["id"], "question": q["question"], "expected": q["expected"],
            "llm_only": a.answer, "kg_grounded": b.answer,
            "correct_A": va, "correct_B": vb, "check_A": why_a, "check_B": why_b,
            "answer_model_B": b.model, "generation_note_B": b.generation_note,
            "evidence_A": "No",
            "evidence_B": "Yes" if b.evidence and b.cited else ("No (gap reported)" if b.gaps else "No"),
            "unsupported_numbers_A": numbers_not_supported(a.answer, q["expected"]),
            "unsupported_numbers_B": numbers_not_supported(b.answer, ev_text),
            "cited_B": b.cited, "unknown_citations_B": b.uncited_or_unknown,
            "evidence_items_B": len(b.evidence), "gaps_B": b.gaps,
            "category": ", ".join(q.get("category", [])), "seconds": round(time.time() - t0, 1)}
        rows.append(row)
        raw.write(json.dumps({"question": q, "A": a.to_dict(), "B": b.to_dict(), "row": row}, ensure_ascii=False) + "\n")
        print(f"{q['id']}: A={va} B={vb}  ({why_b})", flush=True)
    raw.close()
    cols = ["CQ", "question", "expected", "llm_only", "kg_grounded", "correct_A", "correct_B", "evidence_A", "evidence_B"]
    with open(out / "comparison.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for r in rows:
            w.writerow({k: (json.dumps(v) if isinstance(v, list) else v) for k, v in r.items()})
    with open(out / "manual_review.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["CQ", "auto_correct_A", "auto_correct_B", "final_correct_A", "final_correct_B",
                    "hallucinated_or_unsupported_claims_A", "hallucinated_or_unsupported_claims_B", "grounding_helped", "notes"])
        for r in rows:
            w.writerow([r["CQ"], r["correct_A"], r["correct_B"], "", "",
                        "; ".join(r["unsupported_numbers_A"]), "; ".join(r["unsupported_numbers_B"]), "", ""])
    md = ["| CQ / question | Expected answer | LLM only | KG-grounded | Correct? A / B | Evidence available? A / B |",
          "|---|---|---|---|---|---|"]
    clip = lambda s, n=220: s.replace("\n", " ").replace("|", "/")[:n] + ("…" if len(s) > n else "")
    for r in rows:
        md.append(f"| {r['CQ']}: {clip(r['question'], 120)} | {clip(r['expected'], 160)} | {clip(r['llm_only'])} | "
                  f"{clip(r['kg_grounded'])} | {r['correct_A']} / {r['correct_B']} | {r['evidence_A']} / {r['evidence_B']} |")
    try:
        question_label = str(question_path.resolve().relative_to(ROOT))
    except ValueError:
        question_label = str(question_path)
    summary = {"model": qa.llm.name, "settings": qa.cfg["llm"], "n": len(rows), "question_set": question_label,
               "completed_at_utc": datetime.now(timezone.utc).isoformat(),
               "question_set_sha256": hashlib.sha256(question_path.read_bytes()).hexdigest(),
               "qa_source_sha256": hashlib.sha256(b"".join(p.read_bytes() for p in sorted((ROOT / 'src/kisan/qa').glob('*.py')))).hexdigest(),
               "graph_input_sha256": {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                                      for p in (ONTOLOGY_TTL, STRUCTURED, INFERRED, TEXT_INDEX)},
               "grounded_format": "structured claims and evidence IDs" if qa.llm.backend == "ollama" else "text with citations",
               "correct_A_auto": sum(r["correct_A"] == "Yes" for r in rows),
               "correct_B_auto": sum(r["correct_B"] == "Yes" for r in rows),
               "evidence_available_B": sum(r["evidence_B"] == "Yes" for r in rows),
               "answers_with_unsupported_numbers_A": sum(bool(r["unsupported_numbers_A"]) for r in rows),
               "answers_with_unsupported_numbers_B": sum(bool(r["unsupported_numbers_B"]) for r in rows),
               "grounded_llm_answers": sum(r["answer_model_B"] == qa.llm.name for r in rows),
               "evidence_template_fallbacks": sum(r["answer_model_B"].startswith("evidence-template") for r in rows),
               "deterministic_abstentions": sum(r["answer_model_B"].startswith("none") for r in rows),
               "note": "auto verdicts are a first pass; final scores come from manual_review.csv"}
    summary["settings"] = {k: v for k, v in summary["settings"].items() if "key" not in k}
    md += ["", f"**Automatic first-pass score:** LLM-only {summary['correct_A_auto']}/{len(rows)}, "
               f"KG-grounded system {summary['correct_B_auto']}/{len(rows)} (model `{qa.llm.name}`, temperature {qa.cfg['llm']['temperature']}).",
           f"Grounded LLM answers: {summary['grounded_llm_answers']}; evidence-template fallbacks: {summary['evidence_template_fallbacks']}; deterministic abstentions: {summary['deterministic_abstentions']}. Human verdicts are pending."]
    (out / "comparison.md").write_text("\n".join(md), encoding="utf-8")
    (out / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))
    print(f"results in {out}")
    return summary


if __name__ == "__main__":
    run()
