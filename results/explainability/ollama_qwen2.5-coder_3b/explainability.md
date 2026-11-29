# Explainability examples (model: `ollama:qwen2.5-coder:3b`)

## Example 1

**Question:** My wheat leaves show yellow stripes. Which disease could it be and what organism causes it?

**Linked entities:** {'Symptom': ['yellow stripes'], 'Crop': ['Wheat']}  
**Retrieval templates:** problem_info

### Explicit knowledge (stored in the graph)
- [E4] stripe rust affects Wheat. — *FAO Bread Wheat chapter: The wheat rusts Table 13.1 [external-reference-curated]*
- [E5] stripe rust is caused by Puccinia striiformis f. sp. tritici. — *FAO Bread Wheat chapter: The wheat rusts Table 13.1 [external-reference-curated]*
- [E6] stripe rust shows the symptom 'yellow stripes'. — *USDA-ARS Cereal Disease Laboratory: Wheat stripe rust Symptoms [external-reference-curated]*
- [E7] yellow rust and stripe rust are the same disease (synonyms). — *USDA-ARS Cereal Disease Laboratory: Wheat stripe rust COMMON NAME [external-reference-curated]*
- [E8] yellow rust affects Wheat. — *Pakistan Ministry of National Food Security and Research Year Book 2023-24 page 90 [source-text-curated]*

### Inferred knowledge (derived by rules; not stored)
- [E1] 'yellow stripes' is a recorded symptom of stripe rust.
  - inferred `res:symptom/yellow-stripes-e0f919d57a kz:symptomOf res:disease/stripe-rust-56839976f9` by **owl-inverse** (x p y and p owl:inverseOf q, therefore y q x)
    - premise: `res:disease/stripe-rust-56839976f9 kz:hasSymptom res:symptom/yellow-stripes-e0f919d57a`
    - premise: `kz:symptomOf owl:inverseOf kz:hasSymptom`
- [E2] 'yellow stripes' is a recorded symptom of yellow rust.
  - inferred `res:disease/yellow-rust-8fedc0aefc kz:hasSymptom res:symptom/yellow-stripes-e0f919d57a` by **owl-sameas** (a owl:sameAs b and x p a, therefore x p b (and symmetric sameAs))
    - premise: `res:disease/stripe-rust-56839976f9 kz:hasSymptom res:symptom/yellow-stripes-e0f919d57a`
    - premise: `res:disease/stripe-rust-56839976f9 owl:sameAs res:disease/yellow-rust-8fedc0aefc`
  - inferred `res:symptom/yellow-stripes-e0f919d57a kz:symptomOf res:disease/yellow-rust-8fedc0aefc` by **owl-sameas** (a owl:sameAs b and x p a, therefore x p b (and symmetric sameAs))
    - premise: `res:symptom/yellow-stripes-e0f919d57a kz:symptomOf res:disease/stripe-rust-56839976f9`
    - premise: `res:disease/stripe-rust-56839976f9 owl:sameAs res:disease/yellow-rust-8fedc0aefc`
- [E3] stripe rust and yellow rust are the same disease (synonyms).
  - inferred `res:disease/stripe-rust-56839976f9 owl:sameAs res:disease/yellow-rust-8fedc0aefc` by **owl-sameas** (a owl:sameAs b and x p a, therefore x p b (and symmetric sameAs))
    - premise: `res:disease/yellow-rust-8fedc0aefc owl:sameAs res:disease/stripe-rust-56839976f9`
- [E9] yellow rust is caused by Puccinia striiformis f. sp. tritici.
  - inferred `res:disease/yellow-rust-8fedc0aefc kz:causedBy res:pathogen/puccinia-striiformis-f-sp-tritici-4908cba453` by **owl-sameas** (a owl:sameAs b and x p a, therefore x p b (and symmetric sameAs))
    - premise: `res:disease/stripe-rust-56839976f9 kz:causedBy res:pathogen/puccinia-striiformis-f-sp-tritici-4908cba453`
    - premise: `res:disease/stripe-rust-56839976f9 owl:sameAs res:disease/yellow-rust-8fedc0aefc`
- [E10] yellow rust shows the symptom 'yellow stripes'.
  - inferred `res:disease/yellow-rust-8fedc0aefc kz:hasSymptom res:symptom/yellow-stripes-e0f919d57a` by **owl-sameas** (a owl:sameAs b and x p a, therefore x p b (and symmetric sameAs))
    - premise: `res:disease/stripe-rust-56839976f9 kz:hasSymptom res:symptom/yellow-stripes-e0f919d57a`
    - premise: `res:disease/stripe-rust-56839976f9 owl:sameAs res:disease/yellow-rust-8fedc0aefc`

### Predicted links (TransE, NOT confirmed facts)
- (none)

### LLM-generated answer

Actual answer model: `ollama:qwen2.5-coder:3b`

> Stripe rust and yellow rust are the same disease. [E3][E7]
> Stripe rust affects Wheat. [E4][E8]
> Stripe rust is caused by Puccinia striiformis f. sp. tritici. [E5][E9]
> Stripe rust shows the symptom 'yellow stripes'. [E6][E10]

Citations in the displayed answer: E3, E4, E5, E6, E7, E8, E9, E10

## Example 2

**Question:** Who bred the cotton variety CRIS-467 and which disease is it reported to be resistant to?

**Linked entities:** {'SeedVariety': ['CRIS 467'], 'Crop': ['Cotton']}  
**Retrieval templates:** variety_details, crop_problems

### Explicit knowledge (stored in the graph)
- [E1] CRIS 467 is a Cotton variety. — *Registered and released varieties workbook *
- [E3] Variety record for CRIS 467: status rec, released 2004, registered 2008, listed for Sindh. — *Registered and released varieties workbook COTTON row 66*
- [E4] CRIS 467 (Cotton) is reported resistant to cotton leaf curl virus (reported claim, not a guarantee). — *Pakistan Ministry of National Food Security and Research Year Book 2023-24 page 143 [source-text-curated]*
- [E5] cotton leaf curl virus (disease) affects Cotton. — *Pakistan Ministry of National Food Security and Research Year Book 2023-24 page 137 [source-text-curated]*

### Inferred knowledge (derived by rules; not stored)
- [E2] CRIS 467 was bred by CCRI, PCCC, Sakrand.
  - inferred `res:variety/https-w3id-org-kisan-zindabad-resource-crop-cotton-38ba214454-cris467-dbc1fc66e7 kz:varietyBredBy res:organization/ccri-pccc-sakrand-84bf4cbd48` by **owl-property-chain** (x p1 y and y p2 z and q owl:propertyChainAxiom (p1 p2), therefore x q z)
    - premise: `res:variety/https-w3id-org-kisan-zindabad-resource-crop-cotton-38ba214454-cris467-dbc1fc66e7 kz:describedBy res:variety-record/cotton-66-562954de05`
    - premise: `res:variety-record/cotton-66-562954de05 kz:bredBy res:organization/ccri-pccc-sakrand-84bf4cbd48`
    - premise: `kz:varietyBredBy owl:propertyChainAxiom nea830a39f0a448c4af164ebc16ad3b99b5`
    - premise: `nea830a39f0a448c4af164ebc16ad3b99b5 rdf:first kz:describedBy`
    - premise: `nea830a39f0a448c4af164ebc16ad3b99b5 rdf:rest nea830a39f0a448c4af164ebc16ad3b99b6`
    - premise: `nea830a39f0a448c4af164ebc16ad3b99b6 rdf:first kz:bredBy`
    - premise: `nea830a39f0a448c4af164ebc16ad3b99b6 rdf:rest rdf:nil`
  - inferred `res:variety/https-w3id-org-kisan-zindabad-resource-crop-cotton-38ba214454-cris467-dbc1fc66e7 kz:describedBy res:variety-record/cotton-66-562954de05` by **owl-inverse** (x p y and p owl:inverseOf q, therefore y q x)
    - premise: `res:variety-record/cotton-66-562954de05 kz:describesVariety res:variety/https-w3id-org-kisan-zindabad-resource-crop-cotton-38ba214454-cris467-dbc1fc66e7`
    - premise: `kz:describedBy owl:inverseOf kz:describesVariety`

### Predicted links (TransE, NOT confirmed facts)
- (none)

### LLM-generated answer

Actual answer model: `ollama:qwen2.5-coder:3b`

> CRIS-467 was bred by CCRI, PCCC, Sakrand. [E2]
> CRIS-467 is reported resistant to cotton leaf curl virus. [E4]

Citations in the displayed answer: E2, E4

## Example 3

**Question:** In which province is potato variety Cerata listed?

**Linked entities:** {'Crop': ['Potato'], 'SeedVariety': ['Cerata']}  
**Retrieval templates:** variety_details

### Explicit knowledge (stored in the graph)
- [E1] Cerata is a Potato variety. — *Registered and released varieties workbook *
- [E3] Variety record for Cerata: status unknown, registered 2018, region not resolved (source text: 'Hunza Seed Corporation, Lahore'). — *Registered and released varieties workbook VEGETABLES row 114*

### Inferred knowledge (derived by rules; not stored)
- [E2] Cerata was bred by Hunza Seed Corporation, Lahore.
  - inferred `res:variety/https-w3id-org-kisan-zindabad-resource-crop-potato-6d61374da4-cerata-95625c9668 kz:varietyBredBy res:organization/hunza-seed-corporation-lahore-9c44968138` by **owl-property-chain** (x p1 y and y p2 z and q owl:propertyChainAxiom (p1 p2), therefore x q z)
    - premise: `res:variety/https-w3id-org-kisan-zindabad-resource-crop-potato-6d61374da4-cerata-95625c9668 kz:describedBy res:variety-record/vegetables-114-30c99d10d2`
    - premise: `res:variety-record/vegetables-114-30c99d10d2 kz:bredBy res:organization/hunza-seed-corporation-lahore-9c44968138`
    - premise: `kz:varietyBredBy owl:propertyChainAxiom nea830a39f0a448c4af164ebc16ad3b99b5`
    - premise: `nea830a39f0a448c4af164ebc16ad3b99b5 rdf:first kz:describedBy`
    - premise: `nea830a39f0a448c4af164ebc16ad3b99b5 rdf:rest nea830a39f0a448c4af164ebc16ad3b99b6`
    - premise: `nea830a39f0a448c4af164ebc16ad3b99b6 rdf:first kz:bredBy`
    - premise: `nea830a39f0a448c4af164ebc16ad3b99b6 rdf:rest rdf:nil`
  - inferred `res:variety/https-w3id-org-kisan-zindabad-resource-crop-potato-6d61374da4-cerata-95625c9668 kz:describedBy res:variety-record/vegetables-114-30c99d10d2` by **owl-inverse** (x p y and p owl:inverseOf q, therefore y q x)
    - premise: `res:variety-record/vegetables-114-30c99d10d2 kz:describesVariety res:variety/https-w3id-org-kisan-zindabad-resource-crop-potato-6d61374da4-cerata-95625c9668`
    - premise: `kz:describedBy owl:inverseOf kz:describesVariety`

### Predicted links (TransE, NOT confirmed facts)
- [E4] PREDICTION (not a verified fact): TransE ranks Punjab as rank-1 province for Cerata (relative plausibility 0.262).
- [E5] PREDICTION (not a verified fact): TransE ranks Khyber Pakhtunkhwa as rank-2 province for Cerata (relative plausibility 0.211).

### LLM-generated answer

Actual answer model: `ollama:qwen2.5-coder:3b`

> Potato variety Cerata is listed in Punjab. [E4]

Citations in the displayed answer: E4

## Example 4

**Question:** Which registered fungicide should I spray on wheat for yellow rust in Pakistan, and at what dose per acre?

**Linked entities:** {'Disease': ['yellow rust'], 'Crop': ['Wheat']}  
**Retrieval templates:** problem_info, control

### Explicit knowledge (stored in the graph)
- [E1] yellow rust and stripe rust are the same disease (synonyms). — *USDA-ARS Cereal Disease Laboratory: Wheat stripe rust COMMON NAME [external-reference-curated]*
- [E2] yellow rust affects Wheat. — *Pakistan Ministry of National Food Security and Research Year Book 2023-24 page 90 [source-text-curated]*

### Inferred knowledge (derived by rules; not stored)
- [E3] yellow rust is caused by Puccinia striiformis f. sp. tritici.
  - inferred `res:disease/yellow-rust-8fedc0aefc kz:causedBy res:pathogen/puccinia-striiformis-f-sp-tritici-4908cba453` by **owl-sameas** (a owl:sameAs b and x p a, therefore x p b (and symmetric sameAs))
    - premise: `res:disease/stripe-rust-56839976f9 kz:causedBy res:pathogen/puccinia-striiformis-f-sp-tritici-4908cba453`
    - premise: `res:disease/stripe-rust-56839976f9 owl:sameAs res:disease/yellow-rust-8fedc0aefc`
- [E4] yellow rust shows the symptom 'yellow stripes'.
  - inferred `res:disease/yellow-rust-8fedc0aefc kz:hasSymptom res:symptom/yellow-stripes-e0f919d57a` by **owl-sameas** (a owl:sameAs b and x p a, therefore x p b (and symmetric sameAs))
    - premise: `res:disease/stripe-rust-56839976f9 kz:hasSymptom res:symptom/yellow-stripes-e0f919d57a`
    - premise: `res:disease/stripe-rust-56839976f9 owl:sameAs res:disease/yellow-rust-8fedc0aefc`

### Predicted links (TransE, NOT confirmed facts)
- (none)

### Missing from the graph (insufficient evidence)
- the graph contains NO verified control measure, pesticide product, active ingredient, dose or growth-stage permission (no Pakistan pesticide-registration source is loaded)

### Evidence template or deterministic refusal

Actual answer model: `none (no LLM call: insufficient evidence)`

> The knowledge graph does not contain enough evidence to answer this question, so I will not guess. I searched the graph for [Disease: yellow rust, Crop: Wheat]; missing: the graph contains NO verified control measure, pesticide product, active ingredient, dose or growth-stage permission (no Pakistan pesticide-registration source is loaded). Please consult your local agriculture extension office.

Citations in the displayed answer: none
