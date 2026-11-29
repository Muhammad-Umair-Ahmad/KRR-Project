# Explicit facts and symbolic inference examples

Each conclusion is absent from the explicit input graph. Supporting facts and schema axioms below are present in that input. The conclusion is then derived by the documented rule.

## Example 1 subclass

Explicit facts and schema knowledge:

```turtle
<https://w3id.org/kisan-zindabad/resource/crop/barley-b904432b6d> rdf:type kz:CerealCrop .
kz:CerealCrop rdfs:subClassOf kz:Crop .
```

Rule: rdfs9 subclass

Inferred fact:

```turtle
<https://w3id.org/kisan-zindabad/resource/crop/barley-b904432b6d> rdf:type kz:Crop .
```

Absent before reasoning: True. Present afterward: True.

## Example 2 subproperty

Explicit facts and schema knowledge:

```turtle
<https://w3id.org/kisan-zindabad/resource/pdf-chunk/fpls-16-1696872-pdf-2-1-2716e4b9f6> kz:mentionsCrop <https://w3id.org/kisan-zindabad/resource/crop/rice-1b9bc7b737> .
kz:mentionsCrop rdfs:subPropertyOf kz:mentionsEntity .
```

Rule: rdfs7 subproperty

Inferred fact:

```turtle
<https://w3id.org/kisan-zindabad/resource/pdf-chunk/fpls-16-1696872-pdf-2-1-2716e4b9f6> kz:mentionsEntity <https://w3id.org/kisan-zindabad/resource/crop/rice-1b9bc7b737> .
```

Absent before reasoning: True. Present afterward: True.

## Example 3 inverse

Explicit facts and schema knowledge:

```turtle
<https://w3id.org/kisan-zindabad/resource/variety/https-w3id-org-kisan-zindabad-resource-crop-acid-lime-a14454d6a2-narcmex-5d7116d92a> kz:varietyOf <https://w3id.org/kisan-zindabad/resource/crop/acid-lime-a14454d6a2> .
kz:varietyOf owl:inverseOf kz:hasVariety .
```

Rule: owl inverse

Inferred fact:

```turtle
<https://w3id.org/kisan-zindabad/resource/crop/acid-lime-a14454d6a2> kz:hasVariety <https://w3id.org/kisan-zindabad/resource/variety/https-w3id-org-kisan-zindabad-resource-crop-acid-lime-a14454d6a2-narcmex-5d7116d92a> .
```

Absent before reasoning: True. Present afterward: True.
