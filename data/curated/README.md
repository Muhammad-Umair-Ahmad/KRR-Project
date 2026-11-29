# Curated tables (Iteration 2)

These small tables hold the decisions the build step applies to the Iteration 1 graph.
Every row is traceable: it either cites a source file and page/label, or states the rule used.

| File | Purpose |
|---|---|
| `provinces.csv` | Canonical provinces and territories of Pakistan with alternative spellings |
| `region_mapping.csv` | Maps the 46 raw "region" strings in the variety workbook to provinces, a private-sector flag and a resolution status. Organisation names found in the region column are **not** guessed; they stay unresolved. |
| `zone_province.csv` | Links each agro-ecological zone of the crop calendar to its province(s), with the basis (zone name or the zone's own district list) |
| `district_zone.csv` | Retrieval aliases for 23 cities/districts explicitly named in calendar `zoneUnits` cells. Results remain zone-level; no district suitability is inferred. Ambiguous D.I. Khan/Pothowar and Islamabad mappings are excluded. |
| `sheet_category.csv` | Workbook worksheet → crop category class (e.g. `PULSES` → `kz:PulseCrop`) |
| `crop_category_overrides.csv` | Manual category for crops that appear only in the crop calendar |
| `term_merges.csv` | Singular/plural pest terms merged into one entity (variant kept as `skos:altLabel`) |
| `crop_protection_facts.csv` | Disease/pest → crop, disease → pathogen, disease → symptom and variety → resistance facts. Sources: PlantVillage and PlantDoc class labels, Pakistan Year Book 2023-24 pages, FAO and USDA-ARS references |
| `external_sources.csv` | Bibliographic records for sources that are not files in `data/raw/` |

Evidence status values used for new facts:

* `dataset-label` – the crop/disease pair is a class label of a published dataset (no images used)
* `source-text-curated` – manually transcribed from a page of a supplied PDF (page = physical PDF page)
* `external-reference-curated` – taken from an external reference listed in `external_sources.csv`

Not done on purpose: no pesticide product, dose or spray permission is added, because none of the
sources is a Pakistan pesticide-registration list. The application reports "insufficient evidence"
for such questions.


## Scoped advisory additions

`advisory_claims.json` contains 80 selected, paraphrased claims from sixteen primary sources.
Each retains crop, optional variety/problem, jurisdiction/scope, irrigation/stage conditions, edition,
checked date and section/table locator. `data/sources/` holds three text-only source snapshots; their
SHA-256 digests can be checked with `scripts/check_advisory_sources.py`. Four sources have links and
locators without local snapshots. BARI's direct PDF fetch failed certificate validation; its claims were
checked against the indexed official text and this limitation is recorded explicitly.

CCRI and Punjab sources are historical source reports. FAO, PhilRice and UC Davis biology/nonchemical
principles retain their general/global scope; foreign pesticide approvals and varieties were excluded.
No numerical fertilizer/irrigation dose or new chemical authorization was ingested. Source checking is
not independent agronomic validation or proof that a variety is currently registered/available.

The v1.3 crop-health extension adds tomato/potato symptom and nonchemical records, including a separate physiological-disorder class and pest associations. New sources retain URLs and section locators; they do not have local snapshots. Diagnostic weights are authored heuristics, not source-reported probabilities. The original snapshot audit remains limited to its original three sources.
