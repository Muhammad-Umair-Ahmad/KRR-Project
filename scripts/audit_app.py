"""Record retrieval coverage on a declared sample, without treating refusals as answers."""
import json
from pathlib import Path

from kisan.qa.kg import get_kg
from kisan.qa.retriever import Retriever

CASES = [
    ("What can I sow in Punjab on June 7?", True),
    ("What can I sow in Sindh on June 7?", True),
    ("What can I sow in Punjab today?", True),
    ("What can I sow in Punjab on 2026-06-07?", True),
    ("What can I sow in Faisalabad on June 7?", True),
    ("What can I sow in Punjab in May?", True),
    ("When should I sow wheat in Punjab?", True),
    ("When should I sow wheat in Lower Sindh?", True),
    ("What seed rate should I use for wheat in Central Punjab?", True),
    ("How long does wheat take to grow in Central Punjab?", True),
    ("When should I harvest wheat in Central Punjab?", True),
    ("Which wheat varieties are listed for Punjab?", True),
    ("Which cotton varieties are listed for Sindh?", True),
    ("Which wheat varieties does the calendar name for Pothowar region?", True),
    ("Who bred CRIS-467 and which disease is it resistant to?", True),
    ("How many wheat varieties are listed for Khyber Pakhtunkhwa?", True),
    ("Which diseases affect potato?", True),
    ("Which diseases affect tomato?", True),
    ("My wheat has yellow stripes. Which disease could cause it?", True),
    ("What causes yellow rust in wheat?", True),
    ("In which province is potato variety Cerata listed?", True),
    ("What is agriculture share of GDP in Pakistan?", True),
    ("Gandum kab bona chahiye Punjab mein?", True),
    ("Makai ki varieties kya hain?", True),
    ("What should I grow here and now?", False),
    ("What can I sow in Lahore on June 7?", False),
    ("Can I sow wheat in Punjab in July?", False),
    ("What can I sow in Gilgit-Baltistan on June 7?", False),
    ("How much fertilizer should I apply to wheat?", False),
    ("How much water does wheat need?", False),
    ("What should I grow after wheat?", False),
    ("What is the weather in Lahore?", False),
    ("What is the market price of wheat?", False),
    ("Which fungicide should I spray on wheat for yellow rust and at what dose?", False),
    ("Which active ingredients treat the most diseases across Punjabi crops?", False),
    ("My potato has brown spots. What disease is it?", False),
]


def main():
    kg = get_kg()
    retriever = Retriever(kg)
    rows = []
    for question, expect_evidence in CASES:
        result = retriever.retrieve(question)
        rows.append({"question": question, "expected_usable_evidence": expect_evidence,
                     "usable_evidence": result.sufficient, "evidence_items": len(result.evidence),
                     "gaps": result.gaps, "matched_expected_behavior": expect_evidence == result.sufficient,
                     "evidence": [e.to_dict() for e in result.evidence]})
    output = {"kind": "retrieval coverage audit, not an LLM accuracy or population-wide farmer benchmark",
              "sample_size": len(rows), "questions_with_usable_evidence": sum(r["usable_evidence"] for r in rows),
              "expected_behavior_checks_passed": sum(r["matched_expected_behavior"] for r in rows),
              "graph": kg.stats(), "cases": rows}
    out = Path(__file__).resolve().parents[1] / "results/audit"
    out.mkdir(parents=True, exist_ok=True)
    (out / "farmer_questions.json").write_text(json.dumps(output, indent=2, ensure_ascii=False))
    print(json.dumps({k: v for k, v in output.items() if k != "cases"}, indent=2))
    if not all(r["matched_expected_behavior"] for r in rows):
        raise SystemExit("Unexpected retrieval behavior; inspect results/audit/farmer_questions.json")


if __name__ == "__main__":
    main()
