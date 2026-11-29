# Current runnable KRR evidence

Full explicit instance graph: **312,852 triples**; ontology: **838 triples**.
Structured reasoner input: **199,413**; freshly derived delta: **62,104**.
Counts use different graph projections. A stored source assertion is not automatically agricultural truth.

## Source to RDF

Open `data/raw/Crop_Calendar_Data_All.xlsx`, sheet **Crop Calendar Data**, row **3**.
Cells: `{"B": "Wheat, bread", "C": "Upland Balochistan", "E": "15", "F": "9", "G": "30", "H": "11", "J": "110", "K": "kg/ha"}`. File hash matches the manifest; dates and seed rate match RDF.
Inspect `<https://w3id.org/kisan-zindabad/resource/calendar/row-0003>`, its `rawRow` and `recordOf` edges in `source_trace.ttl` or GraphDB.

## Three freshly derived facts

- DERIVED (rdfs9-subclass): `<https://w3id.org/kisan-zindabad/resource/crop/wheat-cca303e99f> <http://www.w3.org/1999/02/22-rdf-syntax-ns#type> <https://w3id.org/kisan-zindabad/ontology/Crop>`
  - STORED: `<https://w3id.org/kisan-zindabad/resource/crop/wheat-cca303e99f> <http://www.w3.org/1999/02/22-rdf-syntax-ns#type> <https://w3id.org/kisan-zindabad/ontology/CerealCrop>`
  - STORED: `<https://w3id.org/kisan-zindabad/ontology/CerealCrop> <http://www.w3.org/2000/01/rdf-schema#subClassOf> <https://w3id.org/kisan-zindabad/ontology/Crop>`

- DERIVED (owl-inverse): `<https://w3id.org/kisan-zindabad/resource/crop/wheat-cca303e99f> <https://w3id.org/kisan-zindabad/ontology/hasVariety> <https://w3id.org/kisan-zindabad/resource/seedvariety/dharabi-11-784682c1a7>`
  - STORED: `<https://w3id.org/kisan-zindabad/resource/seedvariety/dharabi-11-784682c1a7> <https://w3id.org/kisan-zindabad/ontology/varietyOf> <https://w3id.org/kisan-zindabad/resource/crop/wheat-cca303e99f>`
  - STORED: `<https://w3id.org/kisan-zindabad/ontology/varietyOf> <http://www.w3.org/2002/07/owl#inverseOf> <https://w3id.org/kisan-zindabad/ontology/hasVariety>`

- DERIVED (owl-property-chain): `<https://w3id.org/kisan-zindabad/resource/variety/https-w3id-org-kisan-zindabad-resource-crop-wheat-cca303e99f-16c038-de87809c0b> <https://w3id.org/kisan-zindabad/ontology/varietyBredBy> <https://w3id.org/kisan-zindabad/resource/organization/bari-chakwal-05958fd12d>`
  - DERIVED (owl-inverse): `<https://w3id.org/kisan-zindabad/resource/variety/https-w3id-org-kisan-zindabad-resource-crop-wheat-cca303e99f-16c038-de87809c0b> <https://w3id.org/kisan-zindabad/ontology/describedBy> <https://w3id.org/kisan-zindabad/resource/variety-record/wheat-180-79d0d86477>`
    - STORED: `<https://w3id.org/kisan-zindabad/resource/variety-record/wheat-180-79d0d86477> <https://w3id.org/kisan-zindabad/ontology/describesVariety> <https://w3id.org/kisan-zindabad/resource/variety/https-w3id-org-kisan-zindabad-resource-crop-wheat-cca303e99f-16c038-de87809c0b>`
    - STORED: `<https://w3id.org/kisan-zindabad/ontology/describedBy> <http://www.w3.org/2002/07/owl#inverseOf> <https://w3id.org/kisan-zindabad/ontology/describesVariety>`
  - STORED: `<https://w3id.org/kisan-zindabad/resource/variety-record/wheat-180-79d0d86477> <https://w3id.org/kisan-zindabad/ontology/bredBy> <https://w3id.org/kisan-zindabad/resource/organization/bari-chakwal-05958fd12d>`
  - STORED: `<https://w3id.org/kisan-zindabad/ontology/varietyBredBy> <http://www.w3.org/2002/07/owl#propertyChainAxiom> _:n878c0835be344dad871e36eeb9f77c12b5`
  - STORED: `_:n878c0835be344dad871e36eeb9f77c12b5 <http://www.w3.org/1999/02/22-rdf-syntax-ns#first> <https://w3id.org/kisan-zindabad/ontology/describedBy>`
  - STORED: `_:n878c0835be344dad871e36eeb9f77c12b5 <http://www.w3.org/1999/02/22-rdf-syntax-ns#rest> _:n878c0835be344dad871e36eeb9f77c12b6`
  - STORED: `_:n878c0835be344dad871e36eeb9f77c12b6 <http://www.w3.org/1999/02/22-rdf-syntax-ns#first> <https://w3id.org/kisan-zindabad/ontology/bredBy>`
  - STORED: `_:n878c0835be344dad871e36eeb9f77c12b6 <http://www.w3.org/1999/02/22-rdf-syntax-ns#rest> <http://www.w3.org/1999/02/22-rdf-syntax-ns#nil>`

Every derived conclusion above is absent from the full explicit graph and has recursively checked premises.
This is the project rule subset, not a complete OWL 2 RL reasoner. HermiT validation scope is recorded in preflight.json.

## Query inventory

- `01_planting_on_june_7.rq`
- `02_calendar_variety_breeder.rq`
- `03_wheat_variety_details.rq`
- `04_variety_counts.rq`
- `05_inferred_has_variety.rq`
- `06_inferred_cereal_crops.rq`
- `07_qa_disease_mentions.rq`
- `08_inferred_mentions.rq`
- `09_qa_to_variety_sources.rq`
- `10_qa_quality_flags.rq`
- `11_pdf_provenance.rq`
- `12_report_observations.rq`
- `13_unmatched_calendar_varieties.rq`
- `14_source_coverage.rq`
- `15_wheat_yellow_rust_evidence.rq`
- `16_zones_transitively_in_pakistan.rq`
- `17_punjab_wheat_varieties_chain.rq`
- `18_crop_category_windows.rq`
- `19_variety_records_per_province.rq`
- `20_wheat_problems_evidence.rq`
- `21_yellow_rust_pathogen_sameas.rq`
- `22_symptom_to_disease_to_crop.rq`
- `23_variety_resistance_provenance.rq`
- `24_scoped_advisory_provenance.rq`
- `25_resistance_not_tolerance.rq`
- `26_crop_diagnostic_profiles.rq`
- `26_maturity_time_origin.rq`
- `27_diagnostic_trace.rq`
- `27_treatment_authorization_coverage.rq`
