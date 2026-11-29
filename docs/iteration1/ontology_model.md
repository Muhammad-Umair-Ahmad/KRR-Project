# Ontology model and URI design

## T Box classes

| Class | Label | Superclass |
|---|---|---|
| kz:AgriculturalEntity | Agricultural entity | owl:Thing |
| kz:AgroEcologicalZone | Agroecological zone | kz:Location |
| kz:CalendarRecord | Crop calendar record | kz:SourceRecord |
| kz:CerealCrop | Cereal crop | kz:Crop |
| kz:Country | Country | kz:Location |
| kz:Crop | Crop | kz:AgriculturalEntity |
| kz:Disease | Disease term | kz:AgriculturalEntity |
| kz:DocumentChunk | Searchable PDF passage | kz:SourceRecord |
| kz:DocumentPage | PDF page text | kz:SourceRecord |
| kz:Location | Location | owl:Thing |
| kz:NumericObservation | Source reported numeric observation | kz:SourceRecord |
| kz:Organization | Organization | owl:Thing |
| kz:Pest | Pest term | kz:AgriculturalEntity |
| kz:PlantingWindow | Planting window | kz:CalendarRecord |
| kz:Province | Province or territory | kz:Location |
| kz:QAPair | Unvalidated agriculture question and answer | kz:SourceRecord |
| kz:SeedVariety | Seed variety | kz:AgriculturalEntity |
| kz:SourceDocument | Source document | owl:Thing |
| kz:SourceRecord | Source record | owl:Thing |
| kz:SpreadsheetRow | Spreadsheet row | kz:SourceRecord |
| kz:Symptom | Symptom term | kz:AgriculturalEntity |
| kz:VarietyRecord | Variety list record | kz:SourceRecord |

## Object properties

| Property | Domain | Range |
|---|---|---|
| <http://www.w3.org/ns/prov#wasDerivedFrom> | not declared | not declared |
| kz:bredBy | kz:VarietyRecord | kz:Organization |
| kz:chunkOf | kz:DocumentChunk | kz:DocumentPage |
| kz:describesVariety | kz:VarietyRecord | kz:SeedVariety |
| kz:forCrop | kz:SourceRecord | kz:Crop |
| kz:hasVariety | kz:Crop | kz:SeedVariety |
| kz:inCountry | kz:Location | kz:Country |
| kz:inZone | kz:CalendarRecord | kz:AgroEcologicalZone |
| kz:listedForRegion | kz:VarietyRecord | kz:Location |
| kz:listsVariety | kz:CalendarRecord | kz:SeedVariety |
| kz:locatedIn | kz:Location | kz:Location |
| kz:mentionsCrop | kz:SourceRecord | kz:Crop |
| kz:mentionsDisease | kz:SourceRecord | kz:Disease |
| kz:mentionsEntity | kz:SourceRecord | kz:AgriculturalEntity |
| kz:mentionsPest | kz:SourceRecord | kz:Pest |
| kz:mentionsSymptom | kz:SourceRecord | kz:Symptom |
| kz:observationLocation | kz:NumericObservation | kz:Location |
| kz:pageOf | kz:DocumentPage | kz:SourceDocument |
| kz:rawRow | kz:SourceRecord | kz:SpreadsheetRow |
| kz:recordOf | kz:SourceRecord | kz:SourceDocument |
| kz:varietyOf | kz:SeedVariety | kz:Crop |

## Datatype properties

| Property | Range |
|---|---|
| kz:additionalInformation | http://www.w3.org/2001/XMLSchema#string |
| kz:allYear | http://www.w3.org/2001/XMLSchema#boolean |
| kz:answer | http://www.w3.org/2001/XMLSchema#string |
| kz:chunkIndex | http://www.w3.org/2001/XMLSchema#integer |
| kz:commentsAR | http://www.w3.org/2001/XMLSchema#string |
| kz:commentsEN | http://www.w3.org/2001/XMLSchema#string |
| kz:commentsES | http://www.w3.org/2001/XMLSchema#string |
| kz:commentsFR | http://www.w3.org/2001/XMLSchema#string |
| kz:commentsRU | http://www.w3.org/2001/XMLSchema#string |
| kz:commentsZH | http://www.w3.org/2001/XMLSchema#string |
| kz:cropHeadingRaw | http://www.w3.org/2001/XMLSchema#string |
| kz:duplicateOfRow | http://www.w3.org/2001/XMLSchema#integer |
| kz:endDay | http://www.w3.org/2001/XMLSchema#integer |
| kz:endMonth | http://www.w3.org/2001/XMLSchema#integer |
| kz:endOrdinal | http://www.w3.org/2001/XMLSchema#integer |
| kz:evidenceStatus | http://www.w3.org/2001/XMLSchema#string |
| kz:extractionMethod | http://www.w3.org/2001/XMLSchema#string |
| kz:growingPeriod | http://www.w3.org/2001/XMLSchema#string |
| kz:growingPeriodUnit | http://www.w3.org/2001/XMLSchema#string |
| kz:harvestEnd | http://www.w3.org/2001/XMLSchema#string |
| kz:harvestStart | http://www.w3.org/2001/XMLSchema#string |
| kz:metric | http://www.w3.org/2001/XMLSchema#string |
| kz:numericValue | http://www.w3.org/2001/XMLSchema#decimal |
| kz:pageNumber | http://www.w3.org/2001/XMLSchema#integer |
| kz:period | http://www.w3.org/2001/XMLSchema#string |
| kz:qualityFlags | http://www.w3.org/2001/XMLSchema#string |
| kz:question | http://www.w3.org/2001/XMLSchema#string |
| kz:rawAnswer | http://www.w3.org/2001/XMLSchema#string |
| kz:rawJSON | http://www.w3.org/2001/XMLSchema#string |
| kz:rawQuestion | http://www.w3.org/2001/XMLSchema#string |
| kz:registrationYear | http://www.w3.org/2001/XMLSchema#integer |
| kz:registrationYearRaw | http://www.w3.org/2001/XMLSchema#string |
| kz:releaseYear | http://www.w3.org/2001/XMLSchema#integer |
| kz:releaseYearRaw | http://www.w3.org/2001/XMLSchema#string |
| kz:sha256 | http://www.w3.org/2001/XMLSchema#string |
| kz:sheetName | http://www.w3.org/2001/XMLSchema#string |
| kz:sourceNote | http://www.w3.org/2001/XMLSchema#string |
| kz:sourcePath | http://www.w3.org/2001/XMLSchema#string |
| kz:sourceRow | http://www.w3.org/2001/XMLSchema#integer |
| kz:sourceURL | http://www.w3.org/2001/XMLSchema#anyURI |
| kz:sowingRate | http://www.w3.org/2001/XMLSchema#string |
| kz:sowingRateUnit | http://www.w3.org/2001/XMLSchema#string |
| kz:startDay | http://www.w3.org/2001/XMLSchema#integer |
| kz:startMonth | http://www.w3.org/2001/XMLSchema#integer |
| kz:startOrdinal | http://www.w3.org/2001/XMLSchema#integer |
| kz:statusCode | http://www.w3.org/2001/XMLSchema#string |
| kz:statusRaw | http://www.w3.org/2001/XMLSchema#string |
| kz:text | http://www.w3.org/2001/XMLSchema#string |
| kz:unit | http://www.w3.org/2001/XMLSchema#string |
| kz:zoneDescription | http://www.w3.org/2001/XMLSchema#string |
| kz:zonePractices | http://www.w3.org/2001/XMLSchema#string |
| kz:zoneUnits | http://www.w3.org/2001/XMLSchema#string |

## A Box and source provenance

PlantingWindow binds a crop to a zone, date interval and source row. VarietyRecord binds a source listing to the variety, breeder, source region and historical status/year fields. Keeping the record node prevents source-specific dates and status values being flattened into timeless facts about a variety.

QAPair and DocumentChunk represent source claims/text. mentionsCrop/mentionsDisease/mentionsPest/mentionsSymptom mean only a lexical mention. They do not imply that a disease affects a crop, that a symptom diagnoses it, or that a product treats it.

recordOf and prov:wasDerivedFrom preserve evidence. DocumentChunk → chunkOf → DocumentPage → pageOf → SourceDocument identifies exact physical PDF pages. Every spreadsheet nonempty row retains a cell-addressed JSON object. Duplicate records are not dropped.

## URI design

Schema base: https://w3id.org/kisan-zindabad/ontology/. Resource base: https://w3id.org/kisan-zindabad/resource/. These are design IRIs; no w3id redirect registration or public resolver is claimed.

Entity IRIs contain a resource kind, normalized readable slug and SHA-256 suffix. Variety identity is scoped by crop plus alphanumeric normalized name. Calendar records use worksheet rows. Q&A locators use logical CSV record numbers including the header, rather than physical text-file lines because quoted fields can span lines. Spreadsheet/PDF records include file, sheet/page and row/chunk in the deterministic identity. Row-based identifiers are stable for the archived snapshot; an edited/reordered source should be treated as a new source version and audited by hash.

Source-document identity uses the file name; the manifest records a full content hash. Rebuilds of the unchanged sources preserve IRIs. Provenance across future source versions will require explicit versioned source identifiers.

## Constraints and inference

SHACL checks cardinality, required provenance, class membership and month ranges. Python ingestion additionally checks valid month/day combinations. OWL someValuesFrom describes intended existence under the open-world assumption; it does not prove a supplied record is complete. The local rule subset does not create anonymous existential witnesses.

CerealCrop subClassOf Crop propagates instance types; mentionsCrop subPropertyOf mentionsEntity propagates mention edges; varietyOf inverseOf hasVariety reverses real variety edges; domain/range infer types; locatedIn is transitive. These are symbolic schema consequences, not biological or clinical rules.
