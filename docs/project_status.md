# Current application coverage (v1.3, 29 November 2026)

## Current repository readiness

The full Turtle export is `exports/graphdb/kisan_zindabad_full.ttl` (313,691 explicit triples).
GraphDB import and all 29 queries passed; the requested repository rename remains blocked by
low disk space. Read `exports/graphdb/load-status.json` for the actual loaded ID. The older
low-disk failures below are historical checkpoints, superseded for import status by that record.

Chat renders Markdown and source citations. Photo uploads automatically create a conversation
assessment using the local tomato/potato classifier. Domain questions beginning with “why” now
retrieve new crop evidence instead of explaining an unrelated previous answer; unmatched symptoms
remain explicit gaps. When diagnostic observations lack a graph profile, the model attempt is retained
in the audit and the visible answer falls back to graph possibilities and focused questions. Checks pass 120 backend tests, 57 frontend tests and the production build.
The patched test runner's dependency audit reports zero vulnerabilities.

Unused historical report/document/visualization/ZIP generators are removed. Required data/RDF,
reasoning, evaluation, LLM and image-model setup code remains. No submission ZIP is needed.
This prepares the source checkout for review and a user-created commit; it does not establish a
final submitted hash, team review, instructor access or completion of the consolidated PDF report.

## Conversational chat repair

Chat now enables **Use AI answers** by default. It calls the configured LLM even when no graph
evidence is retrieved, permitting labelled general guidance. Model wording and graph-checked
candidates remain distinct: generated prose is not certified as entailed by citations. The original
strict QA/evaluation pipeline and deterministic graph mode remain available. Unknown product-label
authorization and missing live weather/market feeds are still explicit limits.

The screenshot's September request previously retained the saved date and the UI treated every
empty candidate list as missing evidence. Month requests now store `planning_month` (including a
specified year), match overlapping recurring calendar windows, and persist across location replies.
Clarification states ask for context without claiming graph absence. General questions omit unrelated
farm context; short replies can continue a pending workflow. General answers cannot establish a
crop's farm suitability, and a small local model can still misstate agricultural facts.

Verification: the backend suite passed 116 tests, frontend passed 52 tests and the production build
completed. After the final prompt/context refinement, the 25 farm tests passed again. Real Ollama
requests for September 2027, a Punjab follow-up and photosynthesis completed in approximately
2.7, 4.3 and 1.5 seconds; full outputs are in `results/audit/llm_chat_repair.json`.
Native Chrome confirmed the new checkbox is on by default and the corrected clarification UI.
The larger installed 7B model was tested but took 76 seconds; the existing 3B model remains selected.
These checks demonstrate execution, not general answer accuracy or agronomic validation.

The repository now supports a connected farmer workflow with optional local photo assistance with persistent context and explicit
application rules. Planning remains scoped to wheat, rice and cotton in Punjab and Sindh; health investigations also cover tomato and potato. The wider existing
knowledge graph is preserved in the explorer, planner and original CQ experiment. The sibling directory
remains an untouched backup; this checkout has no runtime dependency on it.

| Pitch question | Implemented behavior | Evidence limits |
|---|---|---|
| What should I grow here and now? | Date/province/zone filtering, supported district aliases, source-backed crop candidates, exclusions and follow-ups | Calendar candidates; no soil/weather/profitability suitability ranking |
| Which variety? | Regional and zone listings, breeders, historical years, scoped resistance/tolerance and maturity, missing-trait/conflict handling | Historical listings; current seed availability/registration and best-yield ranking not established; crop-level dates labelled when variety dates are absent |
| What is wrong with my crop? | Crop-specific multi-symptom differential, growth-stage/plant-part follow-ups, weighted positive/absent observations, adaptive questions, saved cases, English/Roman Urdu/Urdu aliases and optional tomato/potato image suggestions | Possible causes only; no confirmed diagnosis or calibrated diagnostic probability; image assistance is experimental and field accuracy is unmeasured |
| What can I safely spray, and when? | Explicit context/provenance/current-label/registration eligibility gate and missing-evidence answer | Zero reviewed product authorizations loaded; no product or dose recommendation enabled |
| What should I do next? | Scoped nonchemical management, irrigation/fertilizer principles, limited rotation facts, seed-rate conversion and maturity time origin | No farm-specific numerical fertilizer/water schedule or comprehensive rotation planner |

## New knowledge and representation

Eighty paraphrased claims from sixteen primary sources retain crop/variety/problem, source edition and
section/table locator, checked date, jurisdiction/scope and relevant irrigation/stage conditions.
CCRI and Punjab claims remain historical reports. FAO/PhilRice/UC Davis biological associations and
nonchemical principles retain general scope; foreign chemical approvals and varieties were excluded.
Three original text snapshots have checked hashes. Thirteen sources retain URLs/locators without local snapshots;
BARI's direct PDF certificate failure is recorded, with its indexed official text used for source checking.
Source-checked is not independent agronomic validation or proof of currentness.

The ontology adds n-ary AdvisoryClaim records, FarmContext, Recommendation, CriterionEvaluation,
DecisionRule and TreatmentAuthorization. OWL/RDFS facts, inferred links, TransE predictions, user
observations and contextual decisions remain separate. Missing information is unknown; applicable
opposing/supporting claims are surfaced as conflicting. A missing trait never proves unsuitability.

Sessions are stored locally in SQLite; the browser saves only an opaque ID. Reset removes that session
and its history. The local demo has no authentication. Each decision exports RDF/Turtle with context,
rules, criteria and cited records. LLM explanations cannot change criteria, eligibility or quantities;
only exact source-matched sentences are displayed, otherwise cited evidence replaces generated wording.
This conservative mechanism is not a general semantic-entailment checker.

## Executed verification

- Raw ingestion previously reproduced the original 308,064 triples exactly; six raw sources are retained.
- Current full build: 312,852 explicit instance triples, 199,414 application structured/schema triples,
  62,104 inferred triples, 55 classes, 61 object properties and 100 datatype properties.
- SHACL conforms; HermiT reports consistency and no unsatisfiable classes; zero disjointness/functional
  violations. Dates use OWL-compatible dateTime, with source-check day precision encoded at midnight.
- All 27 SPARQL queries ran with inference off/on; TransE ran across three seeds with baselines.
- 105 backend tests pass, including connected sessions, source-backed decisions, conflicts, maturity/conversion,
  incomplete authorizations, negated symptoms, conservative model rendering and RDF export ownership.
- Actual localhost HTTP journey and Streamlit AppTest passed; audit JSONs are in `results/audit/`.
  Browser visual QA remains unavailable because the computer-use browser host is unavailable.
- Thirty authored farmer-workflow fixtures match expected behavior; citation IDs, candidate evidence and
  provenance-locator coverage are checked separately. These are regression fixtures, not a held-out or
  representative estimate that most farmer questions can be answered. Independent agronomic review is
  pending in `results/farmer_journeys/human_review.md`.
- Two live Ollama 3B explanation samples completed; both used the conservative evidence fallback.
  Raw outputs are retained in `results/audit/live_farm_explanations.json`. Original ten-CQ LLM comparison
  results remain separate, with actual errors retained and human review pending.
- GraphDB was unavailable earlier; its importer is supplied. Legacy server results remain historical.

## Remaining work requiring additional evidence or team input

Current Pakistan product registrations plus actual labels are required before enabling treatment advice.
More current crop guides and variety trials are needed for district/soil/water-specific recommendations.
Full Urdu language coverage, voice, live weather and market data remain future integrations.
Independent farmer/agronomist testing is needed before claiming general coverage or field accuracy.
Final report/screenshots, GraphDB demonstration, recording, final commit hash and contributor details
remain deferred submission work; no usernames, recordings or contribution history were invented.

The 25,410 Q&A archive rows remain unvalidated context. Their limited source provenance and known
quality issues prevent automatically turning them into agricultural or chemical instructions. The
GraphRAG PDF is a research paper, not its underlying disease corpus. No image dataset is ingested into the evidence graph; an optional pretrained PlantVillage classifier supplies separately labelled predictions.


## React frontend and real-time 3D welcome

The main website uses React/TypeScript, Tailwind, Three.js/React Three Fiber and GSAP. A floating,
layered soil block progresses through bare soil, seed burial/dirt burst, water/sprout, nutrients/branches
and a lush stylized cotton crop. All five phases and the upward camera orbit use a reversible scroll
mapping with `scrub: 1`. The root always opens a full-screen intro without shared navigation or a footer. Its only chat link
appears in the final chapter and opens `/chat`; the older returning-visitor bypass is removed. The chat page has its own animated
3D companion, pause control, visible mobile navigation and a clearer reading hierarchy.
The scene uses actual 3D geometry; no flat image or SVG replaces it. Reduced motion keeps WebGL and
manual chapter controls. A WebGL failure displays accessible text with access to the assistant.

The complete model contains 13,184 triangles including every particle instance. Headless tests mount the
actual scene, advance frames and verify camera/plant/seed/surface reversal and geometry budget. Forty-eight
frontend regression tests and 105 backend tests pass. Production TypeScript/Vite build and HTTP checks
pass. Visual browser inspection, shader appearance and Android FPS remain unverified because the
browser host is unavailable. The research workspace stays at `/explorer`. No sample answers are faked.
See `web/frontend/README.md` for component boundaries, setup and verification limits.


A subsequent usability pass adds clear per-area identities, larger reading text, labelled source panels,
plain-language evidence states, mobile/desktop entry guidance, protected conversation clearing and
keyboard-operable research tabs. Critical palette contrast and keyboard behaviors have regression tests.
See `docs/usability.md` for the exact scope; real-device and farmer usability remain unverified.


The seed reveal now uses a sculpted shell/seam/hilum, a gravity-shaped descent, restrained dirt impact,
closer camera framing during planting, smoother crop geometry and softer earth/lighting treatment.
Intro tests verify the absence of shared site chrome and early chat links, including with the old
completion preference set. Geometry and reversal tests pass; final visual GPU quality remains unverified.


The chat is now a full-screen application shell with a desktop navigation sidebar and a mobile modal
menu. Home & introduction returns to the root story. The composer stays visible while the conversation
scrolls; farm details open as an optional side panel or a mobile form view. Sidebar keyboard focus,
Escape dismissal and unsent-draft retention when toggling farm details have regression tests.


The research lab now shares the full-screen sidebar/navigation pattern with the chat. Its five tools
remain functional, while the overview distinguishes live inventory from saved validation, inference,
farmer-journey fixtures, TransE rankings and LLM comparison scores. Supporting report text is enlarged,
mobile navigation uses a native dialog, and vertical keyboard tabs are supported. The current checks
pass 48 frontend tests, 105 backend tests and the production build. API/asset verification is recorded
in `results/audit/research_lab.json`; browser/device visual verification remains unavailable.


The crop investigation extension is documented in [crop_doctor.md](crop_doctor.md), including RDF/OWL boundaries, source scope, optional image setup and evaluation limits. The 46 diagnostic fixtures and 30 existing farmer-journey fixtures pass their authored checks; neither establishes field accuracy. Native Chrome verified Roman Urdu input and a negative follow-up; complete mobile/device visual QA remains outstanding.


## Master dashboard repair — 29 November 2026

The full-screen chat inherited `align-items: start` from the older landing layout. Long replies could expand the pane and displace the composer. The workspace now constrains its grid row and stretches the conversation pane, leaving only the transcript scrollable. Native Chrome inspection verified desktop and 440×956 mobile emulation with long answers, a pinned composer, navigation, follow-up entry and source disclosure. Physical-device keyboards, Android FPS and farmer usability remain unmeasured. These checks supersede the earlier browser-unavailable notes for these chat flows only.

Current checks pass 108 backend tests, 50 frontend tests and the production TypeScript/Vite build. Startup automatically rebuilds stale frontend assets after source changes; text-only metadata no longer eagerly imports optional photo dependencies. The remaining 3D chunk-size warning is a performance limitation. See `results/audit/dashboard_repair.json` and the refreshed crop-doctor audit. Submission still requires the consolidated report, reviewed comparison verdicts, GraphDB/live-viva preparation and team/access verification listed in the requirements checklist.


## Live KRR demo audit — 29 November 2026

Fresh SHACL and entity-level HermiT checks pass; the reasoner regenerates 62,104 inferred triples. All 29 SPARQL files execute, with explicit/inferred results refreshed (the runtime trace query intentionally needs a separate decision graph). `scripts/demo_preflight.py` validates a raw workbook hash and date/rate cell mapping, inventories the current TBox, and recursively checks three derivations down to explicit premises. The current model and live demo sequence are in `docs/krr_model.md` and `docs/demo_script.md`.

GraphDB Desktop 11.5.1 now starts, but repository creation is blocked by its critical low-disk-space guard (3.7%, about 16 GB free). No current import or GraphDB query pass is claimed. Existing unrelated repositories were not replaced and disk protection remains enabled. The comparison review in `results/demo/comparison_review.md` discusses all ten saved answers and specific errors, while preserving the original results and pending team verdicts. That historical comparison lacks revision fingerprints and should not be presented as a newly executed run of today's code.


## Protégé and full OWL profile check — 29 November 2026

The actual Protégé 5.6.9 desktop opened the entity export and completed HermiT 1.4.3.456 classification (native log: 3,116 ms, reasoner active). The stricter OWL API OWL2DLProfile checker then detected a missing `dct:modified` annotation declaration and reserved `owl:sameAs` being used as an object-property value in predicate-provenance metadata. Both are corrected: `evidenceProperty` is now an annotation property, and the missing declaration is present. Source instance triples and all 29 query result sets remain unchanged. The rebuilt entity export passes full OWL2-DL profile checking with zero violations, HermiT consistency with no unsatisfiable classes, and SHACL. All 112 backend tests pass.

The corrected model has 55 classes, 61 object properties and 100 datatype properties; annotation metadata is counted separately. The desktop reload was attempted, but subsequent UI automation timed out; corrected-revision desktop reclassification is not claimed. Reopen the current entity OWL file and run HermiT in Protégé before the live viva. Optional local SWRLTab and Fact++ plugins reported startup failures; neither is required by this project's HermiT/RDFLib workflow. No global plugin settings were changed.
