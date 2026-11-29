# Demo / viva script (recording: 3–5 minutes)

1. **Ontology (Protégé, 40 s)**: open `ontology/kisan_zindabad_with_data.owl`, show the class tree
   (Crop categories, PlantHealthProblem, ProtectionEvidence), the property chain on `varietyBredBy`, and the
   disjointness axioms. Start HermiT and show `Barley` inferred as `Crop`.
2. **GraphDB (60 s)**: run `17_punjab_wheat_varieties_chain.rq` with "include inferred" off (0 rows), then on
   (27 rows). Explain the chain `listedInCalendar ∘ inZone`. Run `21_yellow_rust_pathogen_sameas.rq` (`owl:sameAs`)
   and `16_zones_transitively_in_pakistan.rq` (transitivity).
3. **Modern reasoning (40 s)**: `python -m kisan linkpred` output or `results/linkpred/metrics.json`. TransE vs
   frequency baseline (MRR 0.915 vs 0.768 for region, 0.374 vs 0.150 for breeder). Show one
   `completion_predictions.csv` row and say clearly that it is a prediction (Cerata: predicted Punjab, the
   official list says Gilgit-Baltistan).
4. **Application (90 s)**: `streamlit run app/streamlit_app.py`
   * "Who bred the cotton variety CRIS-467 and which disease is it reported to be resistant to?"
     Show the green explicit and blue inferred evidence, the rule, Year Book page 143, and the citations in the answer.
   * "My wheat leaves show yellow stripes. Which disease could it be?" Point out the inverse + sameAs inference.
   * "Which fungicide should I spray on rice for bacterial blight and at what dose?" The answer is
     insufficient evidence, with no LLM call; the unvalidated Q&A records appear only as context.
   * Compare mode on one question: LLM-only vs grounded.
5. **Evaluation (30 s)**: `results/eval/<model>/comparison.md`: score out of 10 for A and B, one hallucination
   example, one case where grounding did not help.
