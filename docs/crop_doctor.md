# Crop investigations (v1.3)

Kisan Zindabad keeps RDF, OWL, RDFLib and SPARQL at the center of its crop-health workflow.
Planning and variety decisions remain scoped to wheat, rice and cotton in Punjab/Sindh. Health
investigations additionally cover tomato and potato. Livestock is outside this implementation.

## Farmer workflow

For photos, open `/chat` and select **Check a leaf photo** beside the composer. Choose **Tomato**
or **Potato**, select a JPEG/PNG/WebP close-up, then select **Check this photo**. The app now runs
local ONNX inference and automatically adds an assessment to the conversation. It shows the model
label/score separately from graph-backed possibilities, asks a symptom follow-up and retains the
decision RDF download. No second manual question is needed after uploading. If explanation fails,
the saved prediction remains visible and the app explains how to retry.

The end-to-end HTTP check in `results/audit/image_end_to_end.json` used one public
[PlantVillage tomato early-blight image](https://github.com/spMohanty/PlantVillage-Dataset/tree/master/raw/color/Tomato___Early_blight).
Actual ONNX inference returned Tomato — Early blight, the graph supplied the corresponding symptom
profile, Ollama explained the result and the next question asked about concentric rings. The check
also verified a persisted yes-response, an exported ImagePrediction trace, invalid-file rejection and
prediction removal. This single public example verifies integration; it is not a held-out accuracy test.

Open `/chat`, choose a reply language, and describe your crop. For example:

- `Mere gandum ke patton par peeli lakeerain hain`
- `Tamatar ke patton par bhuray dhabbe hain`
- `My potato has brown spots but no concentric rings`

The assistant retrieves crop-specific symptom claims using a bound SPARQL query, ranks possible
causes and asks one unanswered symptom question. Yes/No/Not sure, Haan/Nahi/Pata nahi and Urdu
answers update present/absent/unknown observations. Unknown answers are not repeatedly requested.
The ranking is an authored evidence-match heuristic, not a diagnostic probability.

Use **Crop check · observations & optional photo** to inspect recorded observations, start a fresh
investigation or resume a saved case. Use **Farm details** to correct symptoms, record onset, spread,
severity and affected part. Changing crop or field creates a separate case. History stays in the same
conversation, with crop/field labels. Cases and image predictions are isolated by session and case ID.
Old action buttons cannot silently answer a different current investigation.

Results expose supporting and contradicting observations under **Why this result**. Conditional
nonchemical next steps retain the possible cause and source scope. Rapid spread/severe damage
prompts field review. Chemical products and doses remain unavailable without matching reviewed
Pakistan registration and label records; none are loaded.

## Knowledge representation

`ontology/diagnostics_v1_3.ttl` extends the ontology with DiagnosticCase, Observation,
DiagnosticHypothesis, ImagePrediction, FollowUpQuestion and AbioticDisorder. Diseases, pests and
physiological disorders remain distinct. Example: blossom-end rot is an AbioticDisorder, and spider
mites are a Pest. A hypothesis never becomes an assertion that the farmer's crop has a disease.

Downloaded decision Turtle contains the case/crop link, observation concept links and states,
observation timestamps, proposed problem links, supporting source records, question text, rule IDs,
heuristic scores, and any image model revision/score/digest. Source evidence is separate from user
observations and predictions. SHACL validates diagnostic structures as well as the existing graph.
Open `ontology/kisan_zindabad.owl` or the entity-level `kisan_zindabad_with_data.owl` in Protégé.
The runtime decision Turtle is a separate graph, not merged into the canonical knowledge base.

The canonical corpus has 80 scoped advisory claims across 16 sources, including 45 symptom claims.
New extension references are general non-Pakistan guidance with page/section locators; no foreign
pesticide permissions were imported. Source checking is not independent agronomic validation.
The 25,410 archive Q&A rows remain unvalidated and cannot establish diagnostic or treatment facts.

The custom reasoner implements a documented subset of OWL/RDFS. It must reach a fixed point before
writing materialization. The local OWL profile check is partial; HermiT checks the entity-level export,
which excludes text records. Multiple distinct RDF object values for a functional property are flagged
for review, rather than being presented as automatic OWL inconsistency under a unique-name assumption.

## Optional real image assistance

The application uses a pinned third-party MobileNetV3 ONNX classifier through CPU ONNX Runtime.
Weights are installed locally in this checkout; they are ignored by Git. To reproduce elsewhere:

```sh
.venv/bin/pip install -e '.[web,image]'
.venv/bin/python scripts/fetch_crop_model.py
npm --prefix web/frontend run build
.venv/bin/python web/server.py
```

The downloader checks the SHA-256 in `models/crop-doctor/manifest.json`. Its public upstream is
[sarang-sketch/sarox-plangton](https://huggingface.co/sarang-sketch/sarox-plangton), revision
`039a76b89e7caa1cf315b9637aaaa64bf238fbe5`; the publisher declares Apache-2.0. The manifest and
original class/preprocessing configuration are retained. No downloaded Python code is executed.

Photo assistance accepts JPEG/PNG/WebP, up to 6 MB and 16 megapixels, for tomato/potato only.
Preprocessing follows the model's EXIF, RGB, short-side resize, center-crop and normalization settings.
Temperature and the 0.99 threshold come from the upstream configuration, not calibration on Pakistani
field images. Unsupported labels, crop mismatches, low-score and healthy-class outputs do not become
positive disease evidence. Supported image suggestions add at most one ranking point and can conflict
with textual observations. A healthy-class output does not establish that the crop is healthy.

Photos are decoded in memory on the local server and are not retained or uploaded to an external API.
Only a digest and prediction metadata are persisted. The UI provides preview, remove and file-reselection
controls. Text investigations work if the image runtime or weights are absent. Image weights are not
loaded into the browser or the 3D welcome bundle.

This is a closed-set classifier, with no validated out-of-distribution detector. Its upstream dataset is
controlled PlantVillage imagery. The project has not measured field-image accuracy, verified upstream
training/test independence, or trained this model itself. Never report upstream accuracy as this app's
accuracy. Image-only hypotheses remain unconfirmed until observations and field assessment support them.

## Language and ergonomics

English, Urdu and Roman Urdu aliases share graph concepts. English scientific/source labels remain
available. Deterministic assessment summaries, symptom follow-ups and answer buttons support the
selected language; original evidence and some detailed technical text remain English. This is bounded
vocabulary support, not unrestricted translation or speech recognition.

The existing full-screen intro, separate sidebar chat, native mobile navigation, pinned composer,
keyboard entry and reduced-motion garden are preserved. New tools are collapsible to keep conversation
space available. File selection does not automatically upload. Only the latest applicable assessment's
action controls are active. Real-device outdoor readability, screen-reader behavior and farmer testing
remain to be evaluated.

## Reproduce verification

```sh
.venv/bin/python -m kisan build-ontology
.venv/bin/python -m kisan upgrade
.venv/bin/python -m kisan reason
.venv/bin/python -m kisan validate
.venv/bin/python -m kisan eval-diagnostics
.venv/bin/python -m kisan eval-journey
.venv/bin/python -m pytest -q
npm --prefix web/frontend test
npm --prefix web/frontend run build
```

`eval/crop_diagnostics.yaml` contains 46 authored scenarios. Reports separate text, negation,
clarification, Roman Urdu/Urdu and image-integration fixtures. Image-only/combined fixtures inject
model outputs to exercise reasoning; they are not measured classifier predictions. The real ONNX
runtime also has a synthetic-image smoke test, input rejection tests and a real HTTP upload test.
Neither a synthetic image nor fixture agreement measures agricultural accuracy. Independent review,
representative held-out symptom cases and field-photo evaluation remain outstanding.

Inspect `results/crop_diagnostics/results.json`, `results/validation/validation_summary.json`, and
`results/audit/crop_doctor.json`. The Research lab displays saved diagnostic results separately from
live counts and the original LLM/TransE experiments. SPARQL query 26 lists source profiles; query 27
runs on an exported diagnostic trace. Existing competency questions and experiment results are retained.
