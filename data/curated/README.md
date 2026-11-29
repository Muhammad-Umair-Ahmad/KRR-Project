# Curated tables (Iteration 2)

These small tables hold the decisions the build step applies to the Iteration 1 graph.
Every row is traceable: it either cites a source file and page/label, or states the rule used.

| File | Purpose |
|---|---|
| `provinces.csv` | Canonical provinces and territories of Pakistan with alternative spellings |
| `region_mapping.csv` | Maps the 46 raw "region" strings in the variety workbook to provinces, a private-sector flag and a resolution status. Organisation names found in the region column are **not** guessed; they stay unresolved. |
| `zone_province.csv` | Links each agro-ecological zone of the crop calendar to its province(s), with the basis (zone name or the zone's own district list) |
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
