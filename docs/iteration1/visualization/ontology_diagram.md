# Ontology class hierarchy

```mermaid
classDiagram
    Crop <|-- CerealCrop
    CalendarRecord <|-- PlantingWindow
    Location <|-- Province
    Location <|-- Country
    Location <|-- AgroEcologicalZone
    SourceRecord <|-- QAPair
    SourceRecord <|-- DocumentChunk
    SourceRecord <|-- NumericObservation
    SourceRecord <|-- SpreadsheetRow
    SourceRecord <|-- DocumentPage
    SourceRecord <|-- CalendarRecord
    SourceRecord <|-- VarietyRecord
    AgriculturalEntity <|-- Disease
    AgriculturalEntity <|-- Pest
    AgriculturalEntity <|-- Symptom
    AgriculturalEntity <|-- SeedVariety
    AgriculturalEntity <|-- Crop
    VarietyRecord --> Organization : bredBy
    DocumentChunk --> DocumentPage : chunkOf
    VarietyRecord --> SeedVariety : describesVariety
    Location --> Country : inCountry
    VarietyRecord --> Location : listedForRegion
    CalendarRecord --> SeedVariety : listsVariety
    SourceRecord --> Crop : mentionsCrop
    SourceRecord --> Disease : mentionsDisease
    SourceRecord --> Pest : mentionsPest
    SourceRecord --> Symptom : mentionsSymptom
    NumericObservation --> Location : observationLocation
    DocumentPage --> SourceDocument : pageOf
    SourceRecord --> SpreadsheetRow : rawRow
    SourceRecord --> Crop : forCrop
    Crop --> SeedVariety : hasVariety
    CalendarRecord --> AgroEcologicalZone : inZone
    Location --> Location : locatedIn
    SourceRecord --> SourceDocument : recordOf
    SeedVariety --> Crop : varietyOf
    SourceRecord --> AgriculturalEntity : mentionsEntity
```

The T-Box defines types and rules. The A-Box supplies the real crop, calendar, variety, record and source instances.
