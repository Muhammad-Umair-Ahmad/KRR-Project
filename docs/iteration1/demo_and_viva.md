# Demonstration and viva guide

1. Open Ontology/kisan_zindabad_with_data.owl in Protégé using File → Open. The file contains the schema and structured domain instances. Use kisan_zindabad.owl for the small schema-only view. Full corpus text is in instances.ttl/GraphDB.
2. In Entities → Classes, explain AgriculturalEntity → Crop → CerealCrop and SourceRecord → CalendarRecord → PlantingWindow. Show object and datatype properties. Explain why a record node binds crop, zone, dates and provenance together.
3. Select varietyOf and show owl:inverseOf hasVariety. Show mentionsCrop under mentionsEntity. Show domain/range and the PlantingWindow existential restrictions. Explain the difference between OWL inference and SHACL validation.
4. Start HermiT from Reasoner → Start reasoner. Inspect inferred crop types. Protégé can use its own reasoner; GraphDB separately uses OWL2-RL.
5. Open http://localhost:7200, select kisan-zindabad-iteration1 and inspect repository size. Load SPARQL_Queries/02_calendar_variety_breeder.rq into the SPARQL editor. Execute the real calendar → variety ← source record → breeder path.
6. Run query 01 for June 7. Explain leap-year reference ordinals, inclusive endpoints and cross-year windows. Region granularity follows the actual source.
7. Execute queries 05, 06 and 08 with inference enabled and disabled. The explicit-only outputs are empty; inferred outputs are nonempty. Never import inferred.ttl to simulate server reasoning.
8. Open Visualization/graph_explorer.html. Select a node to see actual RDF IRIs and supporting links. The dashed edge is derived, not explicitly stored.
9. Run the advisor commands from README.md. Show a planting lookup, variety lookup, source passage search and missing-evidence response for spray advice.
10. Show Results/validation_summary.json, shacl_report.txt, query_summary.json and graphdb_summary.json. Explain which tests were actually executed and distinguish unresolved prerequisites from successful tests.
11. Explain the source limitations: source-listed Rec/Disc is historical; unvalidated Q&A cannot establish legal pesticide use; text co-mentions are not disease diagnosis; missing data is not a negative real-world fact.
12. Each member must demonstrate their assigned component from Report/team.json and explain at least one multi-hop query and one inference. Muhammad Umair Ahmad covers ontology/reasoning; Malaika Malaika covers RDF/SPARQL implementation. Both must understand the AI-assisted work they present.

## Questions to prepare

- T-Box versus A-Box: schema/rules versus individual source-linked facts.
- RDF versus a plain CSV: a shared vocabulary and links across independently sourced entities.
- Why keep both explicit and inferred triples? To show what reasoning added and avoid calling derived facts source observations.
- Why not call every QA answer a fact? Its upstream provenance, correctness, geography, time and chemical authorization are unknown.
- Why not turn a lexical wheat + rust co-mention into affects(wheat,rust)? A co-mention does not establish that relationship.
- What does domain/range do? It infers the type of subjects/objects; it is not a data-entry validation rule.
- What is the open-world assumption? Unstored knowledge may still be true; missing registration or suitability evidence does not prove nonregistration or unsuitability.
- How are spellings joined? Exact crop-scoped alphanumeric normalization, with original spellings retained; sweet corn and maize are not silently equated.
- What remains for the final project? Validated disease/spray evidence, expanded natural-language retrieval, a tested LLM component and the 10-question LLM-only versus grounded comparison. The present multi-hop mechanism can be extended as the modern graph-reasoning option.
