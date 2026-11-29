"""Command line:  python -m kisan <command>

  build            run the full pipeline: ontology -> upgrade KG -> reason -> queries -> validate -> linkpred
  build-ontology   write ontology/kisan_zindabad.ttl + .owl (v1.1)
  upgrade          build rdf/instances.ttl (+ structured.nt, text_index.jsonl) from the Iteration 1 graph
  reason           materialise inferences with rule provenance (rdf/inferred.nq)
  queries [name]   run sparql/queries/*.rq with and without inference
  validate         SHACL + HermiT + disjointness/functional checks
  linkpred         train/evaluate TransE link prediction (Option A)
  ask "question"   answer one question   [--mode grounded|llm_only|both] [--json]
  chat             interactive question loop (graph loaded once)
  eval             LLM-only vs KG-grounded evaluation on eval/questions.yaml
  explain          write 3 explainability examples (results/explainability/)
"""
from __future__ import annotations

import argparse
import json
import sys


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m kisan", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command")
    ap.add_argument("rest", nargs="*")
    ap.add_argument("--mode", default="grounded", choices=["grounded", "llm_only", "both"])
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--config", default=None)
    a = ap.parse_args(argv)
    c = a.command
    if c in ("build-ontology", "build"):
        from kisan.build.ontology import build
        build()
    if c in ("upgrade", "build"):
        from kisan.build.upgrade_kg import upgrade
        upgrade()
    if c in ("reason", "build"):
        from kisan.reasoning.symbolic import materialise
        materialise()
    if c in ("queries", "build"):
        from kisan.sparql_runner import run_all
        run_all(a.rest[0] if a.rest else None)
    if c in ("validate", "build"):
        from kisan.build.validate import main as validate
        validate()
    if c in ("linkpred", "build"):
        from kisan.reasoning.linkpred import run
        run()
    if c in ("ask", "chat"):
        from kisan.qa.pipeline import KisanQA, render
        qa = KisanQA(a.config)
        modes = ["llm_only", "grounded"] if a.mode == "both" else [a.mode]

        def answer(q):
            for m in modes:
                ans = qa.ask(q, m)
                print(json.dumps(ans.to_dict(), indent=2, ensure_ascii=False) if a.json else render(ans))
                print("-" * 80)

        if c == "ask":
            answer(" ".join(a.rest))
        else:
            print(f"Kisan Zindabad ready ({qa.kg.stats()}). Empty line to quit.")
            while True:
                try:
                    q = input("\nQuestion> ").strip()
                except EOFError:
                    break
                if not q:
                    break
                answer(q)
    if c == "eval":
        from kisan.eval.run_eval import run as run_eval
        run_eval(a.config)
    if c == "explain":
        from kisan.eval.explain import run as run_explain
        run_explain(a.config)
    if c not in {"build", "build-ontology", "upgrade", "reason", "queries", "validate", "linkpred", "ask", "chat",
                 "eval", "explain"}:
        ap.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
