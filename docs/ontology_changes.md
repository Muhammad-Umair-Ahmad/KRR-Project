# Ontology and knowledge-graph changes: v1.0 (Iteration 1) → v1.1 (Iteration 2)

These are the improvements identified in our own review after Iteration 1 (brief: "teams should independently
review and update their existing work"). Numbers come from `results/build/upgrade_report.json` and
`results/reasoning/inference_summary.json`.

| # | Problem found in v1.0 | Change in v1.1 | Effect |
|---|---|---|---|
| 1 | `listedForRegion` pointed to 46 "Location" nodes built from raw text: KP was split across 9 spellings, organisations (e.g. "VRI, AARI, Faisalabad") and sectors ("PVT") were typed as places | `data/curated/region_mapping.csv` maps each raw value to canonical `kz:Province` nodes (several for "Punjab/Sindh"), `kz:listingSector "private"`, `kz:regionResolution`; raw text kept in `kz:listedForRegionRaw`. The 46 messy nodes are removed | KP records 183 → 319; wheat varieties for KP 39 → 70 (checked against the workbook) |
| 2 | `kz:Province` had 0 instances; transitive `kz:locatedIn` was never used | 7 provinces/territories (`inCountry Pakistan`); every zone is `locatedIn` its province(s) (`zone_province.csv`, basis recorded). The explicit zone → Pakistan link is removed | "zone locatedIn Pakistan" is now **inferred** (transitivity + `inCountry ⊑ locatedIn`), query 16 |
| 3 | No disjointness axioms, so "consistent" meant little | 5 `owl:AllDisjointClasses` axioms (top level, agricultural entities, Disease/Pest, Country/Province/Zone, record types) | HermiT consistent with 3,289 individuals; 0 violations in the local check |
| 4 | Only 8 of 99 crops had a category (`CerealCrop`) | 9 new subclasses of `kz:Crop` (Pulse, Oilseed, Vegetable, Fruit, Fodder, Fibre, Sugar, Medicinal, Flower) assigned from the workbook sheet; explicit `a kz:Crop` removed where a category exists | 98 of 99 crops categorised ("Bean" has no source sheet); `a kz:Crop` inferred by rdfs9 (query 18) |
| 5 | Breeder and zone of a variety needed reverse hops | Named inverses `describedBy`, `listedInCalendar`, `hasRecord`, `affectedBy`, `symptomOf`; property chains `varietyBredBy`, `varietyListedInRegion`, `varietyListedInZone`, `cropHasWindowInZone` | 2,743 chain inferences; used by the app and as clean links for TransE |
| 6 | Approved scope "what is wrong with my crop / what can I safely spray" was not modelled | Crop-protection module: `PlantHealthProblem` (⊒ Disease, Pest), `Pathogen`, `ControlMeasure` (Chemical/Cultural), `ActiveIngredient`, `GrowthStage`, `ProtectionEvidence`; properties `affectsCrop`, `causedBy`, `hasSymptom`, `resistantTo`, `controlledBy`, `hasActiveIngredient`, `applicableAtStage` | 61 sourced facts: 37 dataset labels (PlantVillage, PlantDoc), 18 Year Book pages, 6 FAO/USDA. `ControlMeasure` has **no** instances on purpose (no registration source) |
| 7 | "yellow rust" and "stripe rust" were two unrelated terms | `yellow rust owl:sameAs stripe rust` (USDA-ARS) | Pathogen and symptom are inferred for yellow rust (query 21) |
| 8 | Pest duplicates (jassid/jassids, aphid/aphids, whitefly/whiteflies) | Merged; plural kept as `skos:altLabel` | Q&A mentions point to one entity |
| 9 | Single-valued properties not declared | `owl:FunctionalProperty` on forCrop, inZone, describesVariety, bredBy, chunkOf, pageOf, releaseYear, registrationYear, pageNumber (all simple properties, so the ontology stays in OWL 2 DL) | 0 functional violations |
| 10 | Labels like "bredBy", no definitions; 2 unused properties | Readable labels ("bred by"), `rdfs:comment` definitions for all v1.0 terms, `commentsRU`/`commentsAR` removed, version 1.1.0 with `owl:priorVersion` | Easier to read in Protégé |

Known issues not changed: calendar variety spelling twins (`AS 2002` / `AS-2002`); breeder-name variants
(e.g. "Bakkar"/"Bhakkar"); the six `commentsXX` properties could become one language-tagged property.

## v1.2 contextual advisory extension

`advisory_v1_2.ttl` adds FarmContext, Recommendation and its crop/variety/differential/management
specializations, CriterionEvaluation, DecisionRule, AdvisoryClaim and TreatmentAuthorization.
Forty claims from seven sources are represented as scoped records, preserving applicable geography,
irrigation/stage, polarity, trait strength, measurement unit/time origin and source locator/edition.
They are not converted into unconditional treatment, disease-confirmation or suitability facts.

Application-policy results are exported as separate decision graphs, with user-provided context and
criterion states. They are distinct from the canonical explicit graph and the named OWL/RDFS inference
delta. SHACL validates both provenance records and contextual decision structure. OWL-compatible
`xsd:dateTime` replaces unsupported `xsd:date` ranges; day-precision check dates are encoded at midnight.
Source-checked describes provenance review, not independent agronomic truth or current legal validity.

## v1.3 crop-investigation extension

`diagnostics_v1_3.ttl` adds DiagnosticCase, Observation, DiagnosticHypothesis, ImagePrediction, FollowUpQuestion and AbioticDisorder, with disjointness to prevent a hypothesis or prediction becoming a biological problem entity. Case crop, observation concept/state/time and proposed problem links are exported in decision RDF. The corpus now has 80 claims across 16 sources, with original provenance preserved. Symptom retrieval uses a bound SPARQL query. SHACL validates observations, hypotheses and image predictions separately. Protégé exports are rebuilt from the same ontology. The custom reasoner remains a documented subset of OWL/RDFS, and validation reports state their scope. See [crop_doctor.md](crop_doctor.md).
