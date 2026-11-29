# References and how each one was used

Consolidation implementation reference: Ollama structured outputs documentation,
https://docs.ollama.com/capabilities/structured-outputs (consulted 29 November 2026).
The local backend supplies a JSON schema for claim text and supporting evidence IDs,
validates the result, then renders citations. This enforces output structure and known
references; it does not establish semantic correctness. Generation errors are retained
in the actual comparison and must be discussed rather than hidden.

## Methods (independent research for Iteration 2)

1. Bordes, A., Usunier, N., Garcia-Durán, A., Weston, J., & Yakhnenko, O. (2013). Translating embeddings for
   modeling multi-relational data. *NeurIPS 26*. https://papers.nips.cc/paper/5071
   → TransE model (h + r ≈ t), margin ranking loss, corrupted negatives, filtered ranking metrics: `src/kisan/reasoning/linkpred.py`.
2. Ali, M., Berrendorf, M., Hoyt, C. T., et al. (2021). PyKEEN 1.0: a Python library for training and evaluating
   knowledge graph embeddings. *JMLR 22(82)*. https://jmlr.org/papers/v22/20-825.html
   → evaluation protocol (MRR, Hits@k, type-constrained candidates, rank-based baselines), as a reference only.
3. Wang, Q., Mao, Z., Wang, B., & Guo, L. (2017). Knowledge graph embedding: a survey of approaches and
   applications. *IEEE TKDE 29(12)*. https://doi.org/10.1109/TKDE.2017.2754499
   → choosing TransE for a small graph of mostly 1-to-N relations, and its limits.
4. W3C (2012). OWL 2 Web Ontology Language Profiles (2nd ed.), section 4.3 (OWL 2 RL rules).
   https://www.w3.org/TR/owl2-profiles/
   → rule names and semantics of the local reasoner (cax-sco, prp-spo1/2, prp-inv, prp-trp, eq-rep): `symbolic.py`.
5. Lewis, P., Perez, E., Piktus, A., et al. (2020). Retrieval-augmented generation for knowledge-intensive NLP
   tasks. *NeurIPS 33*. https://arxiv.org/abs/2005.11401
   → retrieve-then-generate design; the LLM sees only retrieved context.
6. Pan, S., Luo, L., Wang, Y., Chen, C., Wang, J., & Wu, X. (2024). Unifying large language models and knowledge
   graphs: a roadmap. *IEEE TKDE 36(7)*. https://doi.org/10.1109/TKDE.2024.3352100
   → "KG-enhanced LLM inference" pattern: graph facts as context, provenance for explainability.
7. Edge, D., Trinh, H., Cheng, N., et al. (2024). From local to global: a Graph RAG approach to query-focused
   summarization. arXiv:2404.16130. https://arxiv.org/abs/2404.16130
   → considered; we use entity-centred SPARQL retrieval instead of community summaries, because our questions
   name specific crops, varieties and zones.
8. Wu, H., Xie, N., Wang, X., Fan, J., Li, Y., & Meng, Z. (2026). Crop GraphRAG: pest and disease knowledge base
   Q&A system for sustainable crop protection. *Frontiers in Plant Science 16*:1696872.
   https://doi.org/10.3389/fpls.2025.1696872 (in `data/raw/`)
   → entity types (crop, disease, pest, symptom, pathogen, control measure) and relations (pest harms crop,
   disease manifests as symptom, pathogen causes disease) of our crop-protection module.
9. Robertson, S., & Zaragoza, H. (2009). The probabilistic relevance framework: BM25 and beyond.
   *Foundations and Trends in IR 3(4)*. https://doi.org/10.1561/1500000019 → passage fallback search.
10. Knublauch, H., & Kontokostas, D. (2017). Shapes Constraint Language (SHACL). W3C Recommendation.
    https://www.w3.org/TR/shacl/ → `ontology/shapes.ttl`.

## Data sources

* Crop calendar export (FAO Crop Calendar, Pakistan), FSC&RD registered and released varieties workbook,
  MNFS&R Pakistan Agriculture Year Book 2023-24, FAOSTAT Analytical Brief 131, merged agriculture Q&A corpus,
  Crop GraphRAG paper: see `data/raw/source_manifest.json`.
* PlantVillage class labels: Hughes, D. P., & Salathé, M. (2015). arXiv:1511.08060.
  https://github.com/spMohanty/PlantVillage-Dataset (folder names only, no images)
* PlantDoc class labels: Singh, D. et al. (2020). PlantDoc: a dataset for visual plant disease detection.
  CoDS-COMAD 2020. arXiv:1911.10317. CC BY 4.0. https://github.com/pratikkayal/PlantDoc-Dataset
* Singh, R. P., Huerta-Espino, J., & Roelfs, A. P. (2002). The wheat rusts. In *Bread Wheat* (FAO Plant
  Production and Protection Series 30). https://www.fao.org/3/y4011e/y4011e0g.htm → rust pathogens.
* USDA-ARS Cereal Disease Laboratory. Wheat stripe rust.
  https://www.ars.usda.gov/midwest-area/stpaul/cereal-disease-lab/docs/cereal-rusts/wheat-stripe-rust/
  → stripe rust = yellow rust; stripe symptom.
* PBRR (2026). List of registered and released varieties (22-07-2026).
  https://www.pbrr.gov.pk/SiteImage/Misc/files/Misc/List%20of%20Registered%20and%20Realeased%20Varieties%2022-07-2026.pdf
  → canonical province set used for the region clean-up.

## Software

RDFLib, pySHACL, owlready2 (HermiT), NumPy, Streamlit, Ollama, Protégé, GraphDB.
AI assistance: Claude (Anthropic) for code and documentation drafts; all outputs were run and reviewed by the team.
