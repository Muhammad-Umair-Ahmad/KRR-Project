# Current conceptual TBox and ABox

This describes v1.3. `docs/iteration1/ontology_model.md` is historical. The machine-readable current
schema is `ontology/kisan_zindabad.ttl` (55 classes, 61 object properties, 100 datatype properties).
`results/demo/preflight.json` inventories all declarations from the actual current file.

## TBox — vocabulary and axioms

- `AgriculturalEntity` includes `Crop` and `SeedVariety`; Crop has Cereal, Pulse, Oilseed, Vegetable,
  Fruit, Fodder, Fibre, Sugar, Medicinal and Flower subclasses.
- `Location` specializes into Country, Province and AgroEcologicalZone.
- `SourceRecord` specializes into PlantingWindow/CalendarRecord, VarietyRecord, QAPair,
  DocumentPage, DocumentChunk, SpreadsheetRow, AdvisoryClaim and TreatmentAuthorization.
- `PlantHealthProblem` includes Disease, Pest and AbioticDisorder. Symptom, Pathogen and
  ControlMeasure describe vocabulary; their existence does not authorize a treatment.
- Session vocabulary includes FarmContext, Recommendation and its CropCandidate, VarietyCandidate,
  DifferentialAssessment and ManagementDecision specializations; DiagnosticCase, Observation,
  DiagnosticHypothesis, ImagePrediction and FollowUpQuestion keep runtime assertions separated.

Key axioms: CerealCrop subClassOf Crop; mentionsCrop subPropertyOf mentionsEntity;
varietyOf inverseOf hasVariety; describedBy inverseOf describesVariety;
locatedIn transitive; inCountry subPropertyOf locatedIn;
(describedBy, bredBy) property chain → varietyBredBy. Domains and ranges infer types.
Disjoint classes detect inappropriate conflation, such as a diagnostic hypothesis also being a disease.
Functional properties constrain identity semantics; multiple object values can imply equality under
OWL's lack of a unique-name assumption, so a multiplicity flag alone is not a proved inconsistency.

## ABox — source assertions and individuals

A PlantingWindow links `forCrop`, `inZone`, numeric date bounds and sowing-rate/unit literals to
`recordOf`, `sourceRow` and `rawRow`. A VarietyRecord links `describesVariety`, `bredBy`, source
status/year and region to its workbook provenance. This avoids turning an edition-specific listing
into an eternal fact about a variety. A PDF chunk links through a physical page to its source document.
Scoped AdvisoryClaim records preserve crop/problem/symptom, geography, stage, polarity and source
locator. A QAPair's lexical disease mention is not a sourced biological relationship or spray instruction.

```mermaid
flowchart LR
    Window[PlantingWindow] -->|recordOf| Source[SourceDocument]
    Window -->|forCrop| Crop[Crop individual]
    Window -->|inZone| Zone[Zone individual]
    Window -->|listsVariety| Variety[SeedVariety individual]
    Record[VarietyRecord] -->|describesVariety| Variety
    Record -->|bredBy| Breeder[Organization individual]
    Record -->|recordOf| Source
    Case[DiagnosticCase - runtime] -->|caseCrop| Crop
    Case -->|hasObservation| Observation[Observation - present/absent/unknown]
    Hypothesis[Unconfirmed DiagnosticHypothesis] -->|proposedProblem| Problem[PlantHealthProblem]
```

Open the Turtle files for the full set of predicates. IRIs are stable design identifiers under the
w3id.org/kisan-zindabad namespace; public IRI resolution is not claimed.

## Four distinct knowledge layers

| Layer | Location | Meaning |
|---|---|---|
| Stored canonical assertions | `rdf/instances.ttl` + ontology | Source records and schema; 312,852 instance triples + 839 schema triples |
| Structured projection | `rdf/structured.nt` + ontology | App/reasoner view without long text; 199,414 triples |
| OWL/RDFS entailment delta | `rdf/inferred.nq` | 62,104 locally derived triples, named by rule; not imported as explicit GraphDB data |
| Session decisions/predictions | Downloaded trace Turtle, SQLite sessions | User observations, procedural criteria and unconfirmed hypotheses/model outputs |

The structured inference delta overlaps some assertions in the full source graph; adding its count to
the full graph size is not a valid union count. Current full explicit union is 313,691 triples and the
full union with the saved delta is 374,426. `python -m kisan queries` computes the latter directly.

## Reasoning and validation boundaries to explain in viva

RDF supplies triples and IRIs; RDFS supplies subclass/subproperty/domain/range typing; OWL adds inverse,
transitivity, chains, identity and disjointness semantics. RDFLib stores/queries the graphs; the project
forward-chainer implements the used OWL/RDFS subset with rule explanations, not all OWL 2 RL.
HermiT independently checks the entity-level OWL export. SHACL checks required fields and data shapes
on full explicit instances; separate shapes validate runtime decision traces.

OWL uses an open world: a missing statement does not establish falsehood. Closed-world application
policies can say “not eligible on the loaded evidence” or “authorization missing,” but that is not an
OWL negative biological conclusion. Heuristic symptom scores and TransE/image predictions are not
probabilities or asserted truth. An LLM explains retrieved evidence; it can still omit or distort facts.

Current checks: SHACL conforms; entity-level HermiT consistent with no unsatisfiable classes; zero
reported local disjointness/functional multiplicity violations. The structural OWL profile check is
partial, not a complete OWL2-DL profile certification. The HermiT export excludes long text records;
these checks do not establish completeness, source freshness or agronomic accuracy.


## Full OWL2-DL profile verification

A stricter OWL API check found and corrected two issues on 29 November: the missing declaration of `dct:modified` as an annotation property, and a provenance predicate that was an object property with `owl:sameAs` as its value. `evidenceProperty` is now annotation metadata, preserving identical RDF source triples and SPARQL matching while avoiding reserved vocabulary being interpreted as a domain individual. Its former object-property domain axiom is removed; protection-evidence records retain their explicit types.

Run `python scripts/check_owl_profile.py` with installed Protégé and a JDK to independently check the complete entity export with OWL API's OWL2DLProfile. The result is stored separately in `results/validation/owlapi_profile.json` with the exact checked file hash. The fast structural check in `python -m kisan validate` remains a partial check. Full OWL2-DL conformance, HermiT consistency and SHACL conformance are distinct checks.
