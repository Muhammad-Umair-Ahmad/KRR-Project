# Four minute demonstration

1. Open `web/server.py` through `python web/server.py`. Show graph/model health and explain that
   images are outside the current scope. Ask a new crop/zone/date question; show source rows and citations.
2. Use the sowing planner for 7 June in Punjab, then change the date and location. Explain recurring
   calendar windows and why these are historical source listings rather than a weather forecast.
3. Ask about wheat seed rate or harvest in Central Punjab, then CRIS-467's breeder and reported
   resistance. Expand the evidence and distinguish explicit facts, inferred property chains and model text.
4. Ask about yellow stripes on wheat. Show the symptom-to-disease path and source provenance.
   Ask for a fungicide/dose: show the missing registration/label evidence response without a guessed product.
5. Show `python -m kisan queries`, a multi-hop query and three rule examples; show TransE's held-out
   metrics with frequency/random baselines. Predictions remain labelled and never become verified facts.
6. Open the original-question A/B comparison, raw model answers and manual review. Discuss actual
   errors, incomplete answers, template fallbacks if present, and questions where grounding did not help.

Before recording, open the current OWL file in Protégé/HermiT and start GraphDB independently.
Use `scripts/graphdb.py` for the dedicated Iteration 2 repository; do not import `rdf/inferred.nq`.
Record real execution. The report still needs the actual recording URL, final commit hash and reviewed
individual contributions when the team is ready to submit.

## Connected workflow demonstration

Start in **My farm advisor**. Set Punjab, 7 June 2026 and irrigated; ask what to grow. Inspect the rice
and cotton candidates and why wheat is excluded by the loaded calendar. Choose rice, inspect historical
variety listings, then report diamond-shaped leaf spots at tillering. Show the rice-blast differential,
follow-up questions and cited biological source; do not present it as a confirmed diagnosis. View
management information for that possibility, then ask for a fungicide: show that no authorization is
loaded. Download the RDF decision and distinguish procedural application rules from OWL/RDFS rules.

Reload to show retained farm context, then reset the local session. Show the separate 30-scenario
benchmark alongside the original ten-CQ LLM comparison; explain the independent-review limitations.
