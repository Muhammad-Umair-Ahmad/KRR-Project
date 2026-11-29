"""KG retrieval: question -> intents -> SPARQL templates -> numbered Evidence with provenance.

Every Evidence item records which triples support it and whether each triple is explicit, inferred
(with the rule) or predicted. Nothing here calls an LLM.
"""
from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field

from rdflib import OWL, RDF

from kisan.qa.kg import KG, Evidence, KZ, norm, rule_text
from kisan.qa.linker import MONTHS, Linker, Links, ordinal

PFX = """PREFIX kz: <https://w3id.org/kisan-zindabad/ontology/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
"""

INTENT_WORDS = {
    "planting": ["sow", "sown", "sowing", "plant", "planting", "grow", "cultivate", "calendar", "window", "season"],
    "varieties": ["variety", "varieties", "seed", "seeds", "cultivar", "cultivars", "registered", "released", "listed"],
    "breeder": ["bred", "breeder", "breeding", "developed", "institute", "who made", "who developed"],
    "problems": ["disease", "diseases", "pest", "pests", "problem", "attack", "attacks", "affect", "affects",
                 "infect", "symptom", "symptoms", "wrong", "damage", "insect", "virus", "rust", "blight", "spot", "spots",
                 "leaves", "wilting", "yellowing", "curl", "curling", "rot", "sick"],
    "control": ["spray", "pesticide", "fungicide", "insecticide", "chemical", "dose", "dosage", "treat",
                "treatment", "control", "cure", "medicine", "active ingredient", "kill"],
    "resistance": ["resist", "resistant", "resistance", "tolerant", "tolerance"],
    "pathogen": ["cause", "causes", "caused", "pathogen", "fungus", "organism"],
    "count": ["how many", "number of", "count"],
    "zones": ["zone", "zones", "region", "regions", "area", "areas"],
    "region": ["province", "listed for", "which region", "where is"],
}


@dataclass
class Retrieval:
    question: str
    links: Links
    intents: list
    evidence: list = field(default_factory=list)
    gaps: list = field(default_factory=list)          # what was asked but has no evidence
    side_notes: list = field(default_factory=list)    # unvalidated text shown to user, not to LLM
    queries: list = field(default_factory=list)       # SPARQL actually executed

    @property
    def sufficient(self) -> bool:
        return any(e.kind in ("explicit", "inferred", "source-text") for e in self.evidence)


def has(q: str, words) -> bool:
    return any(re.search(rf"\b{re.escape(w)}\b", q) for w in words)


def iri(x) -> str:
    return f"<{x}>"


class Retriever:
    def __init__(self, kg: KG):
        self.kg = kg
        self.linker = Linker(kg)
        self._bm25 = None

    # ------------------------------------------------------------------ public
    def retrieve(self, question: str, max_evidence: int = 40) -> Retrieval:
        q = question.lower()
        links = self.linker.link(question)
        intents = [k for k, ws in INTENT_WORDS.items() if has(q, ws)]
        E = links.entities
        if links.date or links.month:
            intents.append("planting")
        if E.get("SeedVariety") and "variety_details" not in intents:
            intents.append("variety_details")
        if E.get("Organization"):
            intents.append("breeder_varieties")
        if (E.get("Disease") or E.get("Pest") or E.get("Symptom") or E.get("Pathogen")) and "problem_info" not in intents:
            intents.append("problem_info")
        r = Retrieval(question, links, sorted(set(intents)))
        I = set(r.intents)
        for name in ("variety_details", "breeder_varieties", "problem_info", "crop_problems", "province_zones", "control"):
            setattr(self, name, self._logged(name, getattr(type(self), name).__get__(self)))
        if "breeder_varieties" in I:
            self.breeder_varieties(r)
        if "planting" in I and not E.get("SeedVariety"):
            self.planting(r)
        if ("varieties" in I or "count" in I) and E.get("Crop") and not E.get("SeedVariety") and not E.get("Organization") \
                and not E.get("AgroEcologicalZone") and not has(q, ["calendar", "recommended", "recommend"]) \
                and not ({"problems", "resistance", "control"} & I and not E.get("Province")):
            self.varieties(r)
        if "variety_details" in I:
            self.variety_details(r)
        if "varieties" in I and E.get("Crop") and (E.get("AgroEcologicalZone") or
                (E.get("Province") and has(q, ["calendar", "recommended", "recommend", "zone", "zones"]))):
            self.zone_varieties(r)
        if "problem_info" in I:
            self.problem_info(r)
        if ("problems" in I or "resistance" in I) and E.get("Crop") and not (E.get("Disease") or E.get("Pest") or E.get("Symptom")):
            self.crop_problems(r)
        if "zones" in I and E.get("Province") and "planting" not in I:
            self.province_zones(r)
        if "control" in I:
            self.control(r)
        if not r.evidence:
            self.observations(r)
        if not r.evidence:
            self.text_search(r)
        # number the evidence
        seen, unique = set(), []
        for e in r.evidence:
            if e.statement not in seen:
                seen.add(e.statement)
                unique.append(e)
        r.evidence = unique[:max_evidence]
        for i, e in enumerate(r.evidence, 1):
            e.id = f"E{i}"
        return r

    # ------------------------------------------------------------------ helpers
    @staticmethod
    def _logged(name, fn):
        def wrapper(r, *a, **k):
            r.queries.append({"template": name, "sparql": f"(direct graph lookups over explicit + inferred triples: {name})"})
            return fn(r, *a, **k)
        return wrapper

    def _run(self, r: Retrieval, name: str, q: str):
        r.queries.append({"template": name, "sparql": q.strip()})
        return list(self.kg.g.query(PFX + q))

    def _ev(self, statement, triples, source="", locator="", kind=None):
        T = [self.kg.triple(*t) for t in triples]
        inferred = [t for t in T if t[3] == "inferred"]
        k = kind or ("inferred" if inferred else "explicit")
        return Evidence(statement=statement, kind=k, source=source, locator=locator, triples=T,
                        rule=", ".join(f"{x} ({rule_text(x)})" for x in sorted({t[4] for t in inferred})) if inferred else "")

    def _values(self, var, nodes):
        return f"VALUES ?{var} {{ {' '.join(iri(n) for n in nodes)} }}" if nodes else ""

    def _province_zones(self, provinces):
        if not provinces:
            return None
        rows = self.kg.g.query(PFX + f"SELECT DISTINCT ?z WHERE {{ {self._values('p', provinces)} ?z a kz:AgroEcologicalZone ; kz:locatedIn ?p }}")
        return [row.z for row in rows]

    # ------------------------------------------------------------------ intents
    def planting(self, r: Retrieval):
        L, kg = r.links, self.kg
        crops, zones = L.entities.get("Crop", []), list(L.entities.get("AgroEcologicalZone", []))
        provinces = L.entities.get("Province", [])
        if provinces:
            zones += self._province_zones(provinces) or []
        q = f"""SELECT ?w ?crop ?zone ?sm ?sd ?em ?ed ?so ?eo ?all ?row ?rate ?unit ?src WHERE {{
          {self._values('crop', crops)} {self._values('zone', zones)}
          ?w a kz:PlantingWindow ; kz:forCrop ?crop ; kz:inZone ?zone ; kz:allYear ?all ; kz:sourceRow ?row ; kz:recordOf ?src .
          OPTIONAL {{ ?w kz:startMonth ?sm ; kz:startDay ?sd ; kz:startOrdinal ?so }}
          OPTIONAL {{ ?w kz:endMonth ?em ; kz:endDay ?ed ; kz:endOrdinal ?eo }}
          OPTIONAL {{ ?w kz:sowingRate ?rate ; kz:sowingRateUnit ?unit }} }}"""
        rows = self._run(r, "planting_windows", q)
        target = L.date[2] if L.date else None
        out = []
        for row in rows:
            so, eo = (int(row.so) if row.so is not None else None), (int(row.eo) if row.eo is not None else None)
            allyear = str(row.all).lower() == "true"
            if target is not None:
                if not allyear and (so is None or eo is None):
                    continue
                inside = allyear or (so <= eo and so <= target <= eo) or (so > eo and (target >= so or target <= eo))
                if not inside:
                    continue
            elif L.month:
                ms, me = ordinal(L.month, 1), ordinal(L.month, 28)
                if not allyear and (so is None or eo is None):
                    continue
                overl = allyear or (so <= eo and so <= me and eo >= ms) or (so > eo and (me >= so or ms <= eo))
                if not overl:
                    continue
            out.append(row)
        if not out:
            r.gaps.append("no crop-calendar sowing window matches the crop/zone/date asked")
            return
        for row in sorted(out, key=lambda x: (kg.label(x.crop), kg.label(x.zone)))[:30]:
            mn = lambda m: list(MONTHS)[int(m) - 1].title() if m is not None else "?"
            when = "all year" if str(row.all).lower() == "true" else f"{row.sd} {mn(row.sm)} to {row.ed} {mn(row.em)}"
            prov = [p for p in kg.g.objects(row.zone, KZ.locatedIn) if (p, KZ.inCountry, None) in kg.g and p != row.zone]
            ptxt = f" (zone in {', '.join(kg.label(p) for p in prov)})" if prov else ""
            rate = f"; sowing rate {row.rate} {row.unit}" if row.rate is not None else ""
            triples = [(row.w, KZ.forCrop, row.crop), (row.w, KZ.inZone, row.zone)] + \
                      [(row.zone, KZ.locatedIn, p) for p in prov]
            varieties = [kg.label(v) for v in kg.g.objects(row.w, KZ.listsVariety)]
            vtxt = f"; calendar names varieties {', '.join(varieties[:6])}" if varieties else ""
            r.evidence.append(self._ev(
                f"Sowing window for {kg.label(row.crop)} in {kg.label(row.zone)}{ptxt}: {when}{rate}{vtxt}.",
                triples, kg.label(row.src), f"crop calendar row {row.row}"))

    def varieties(self, r: Retrieval):
        L, kg = r.links, self.kg
        crops, provinces = L.entities.get("Crop", []), L.entities.get("Province", [])
        q = f"""SELECT ?v ?crop ?rec ?status ?rel ?reg ?org ?prov ?row ?src WHERE {{
          {self._values('crop', crops)} {self._values('prov', provinces)}
          ?rec a kz:VarietyRecord ; kz:forCrop ?crop ; kz:describesVariety ?v ; kz:sourceRow ?row ; kz:recordOf ?src .
          OPTIONAL {{ ?rec kz:statusCode ?status }} OPTIONAL {{ ?rec kz:releaseYear ?rel }}
          OPTIONAL {{ ?rec kz:registrationYear ?reg }} OPTIONAL {{ ?rec kz:bredBy ?org }}
          {'?rec kz:listedForRegion ?prov .' if provinces else 'OPTIONAL { ?rec kz:listedForRegion ?prov }'} }}"""
        rows = self._run(r, "variety_records", q)
        if not rows:
            r.gaps.append("no variety-list record for the crop/province asked")
            return
        by_crop = defaultdict(set)
        for row in rows:
            by_crop[row.crop].add(row.v)
        for crop, vs in by_crop.items():
            ptxt = f" listed for {', '.join(kg.label(p) for p in provinces)}" if provinces else ""
            r.evidence.append(self._ev(
                f"The variety workbook lists {len(vs)} distinct {kg.label(crop)} varieties{ptxt} "
                f"({len({x.rec for x in rows if x.crop == crop})} listing records).",
                [(next(iter(vs)), KZ.varietyOf, crop)], kg.label(rows[0].src), "aggregate over variety records"))
        rows = sorted(rows, key=lambda x: (-(int(x.rel) if x.rel is not None else 0), kg.label(x.v)))
        shown = set()
        for row in rows:
            if row.v in shown or len(shown) >= 15:
                continue
            shown.add(row.v)
            bits = [f"status {row.status}" if row.status else "", f"released {row.rel}" if row.rel else "",
                    f"registered {row.reg}" if row.reg else "", f"bred by {kg.label(row.org)}" if row.org else "",
                    f"listed for {kg.label(row.prov)}" if row.prov else ""]
            triples = [(row.rec, KZ.describesVariety, row.v), (row.rec, KZ.forCrop, row.crop)]
            if row.org:
                triples.append((row.rec, KZ.bredBy, row.org))
            if row.prov:
                triples.append((row.rec, KZ.listedForRegion, row.prov))
            r.evidence.append(self._ev(f"{kg.label(row.crop)} variety {kg.label(row.v)}: " + ", ".join(b for b in bits if b) + ".",
                                       triples, kg.label(row.src), f"{kg.g.value(row.rec, KZ.sheetName)} row {row.row}"))

    def variety_details(self, r: Retrieval):
        kg = self.kg
        for v in r.links.entities.get("SeedVariety", [])[:3]:
            crop = kg.g.value(v, KZ.varietyOf)
            r.evidence.append(self._ev(f"{kg.label(v)} is a {kg.label(crop)} variety.", [(v, KZ.varietyOf, crop)],
                                       "Registered and released varieties workbook", ""))
            for org in kg.g.objects(v, KZ.varietyBredBy):
                rec = next((x for x in kg.g.objects(v, KZ.describedBy) if (x, KZ.bredBy, org) in kg.g), None)
                ev = self._ev(f"{kg.label(v)} was bred by {kg.label(org)}.",
                              [(v, KZ.varietyBredBy, org), (v, KZ.describedBy, rec), (rec, KZ.bredBy, org)],
                              "Registered and released varieties workbook", f"row {kg.g.value(rec, KZ.sourceRow)}")
                r.evidence.append(ev)
            for rec in kg.g.objects(v, KZ.describedBy):
                bits = []
                for p, name in ((KZ.statusCode, "status"), (KZ.releaseYear, "released"), (KZ.registrationYear, "registered")):
                    val = kg.g.value(rec, p)
                    if val is not None:
                        bits.append(f"{name} {val}")
                regs = [kg.label(x) for x in kg.g.objects(rec, KZ.listedForRegion)]
                raw = kg.g.value(rec, KZ.listedForRegionRaw)
                bits.append(f"listed for {', '.join(regs)}" if regs else f"region not resolved (source text: '{raw}')")
                r.evidence.append(self._ev(f"Variety record for {kg.label(v)}: " + ", ".join(bits) + ".",
                                           [(rec, KZ.describesVariety, v)], "Registered and released varieties workbook",
                                           f"{kg.g.value(rec, KZ.sheetName)} row {kg.g.value(rec, KZ.sourceRow)}"))
                if not regs:
                    self._predicted_region(r, v)
            for z in kg.g.objects(v, KZ.varietyListedInZone):
                w = next(x for x in kg.g.objects(v, KZ.listedInCalendar) if (x, KZ.inZone, z) in kg.g)
                r.evidence.append(self._ev(f"The crop calendar names {kg.label(v)} for zone {kg.label(z)}.",
                                           [(v, KZ.varietyListedInZone, z), (w, KZ.listsVariety, v), (w, KZ.inZone, z)],
                                           "Crop calendar export", f"row {kg.g.value(w, KZ.sourceRow)}"))
            self._resistance(r, subject=v)

    def zone_varieties(self, r: Retrieval):
        """Varieties named by crop-calendar windows of a zone (property chain varietyListedInZone, inferred),
        with breeder (property chain varietyBredBy, inferred) when the variety is in the variety workbook."""
        kg, E = self.kg, r.links.entities
        zones = list(E.get("AgroEcologicalZone", [])) + (self._province_zones(E.get("Province", [])) or [])
        crops = E.get("Crop", [])
        q = f"""SELECT ?v ?z ?w ?org WHERE {{ {self._values('z', zones)} {self._values('c', crops)}
              ?v kz:varietyListedInZone ?z ; kz:varietyOf ?c ; kz:listedInCalendar ?w . ?w kz:inZone ?z .
              OPTIONAL {{ ?v kz:varietyBredBy ?org }} }}"""
        rows = self._run(r, "calendar_varieties_in_zone", q)
        if not rows:
            r.gaps.append("the crop calendar names no variety of this crop for the zone(s) asked")
        for row in sorted(rows, key=lambda x: (kg.label(x.z), kg.label(x.v))):
            triples = [(row.v, KZ.varietyListedInZone, row.z), (row.w, KZ.listsVariety, row.v), (row.w, KZ.inZone, row.z)]
            bred = ""
            if row.org is not None:
                bred = f"; bred by {kg.label(row.org)} (variety workbook)"
                triples.append((row.v, KZ.varietyBredBy, row.org))
            else:
                bred = "; no matching entry with a breeder in the variety workbook"
            r.evidence.append(self._ev(f"The crop calendar names {kg.label(kg.g.value(row.v, KZ.varietyOf))} variety "
                                       f"{kg.label(row.v)} for zone {kg.label(row.z)}{bred}.", triples,
                                       "Crop calendar export + variety workbook", f"calendar row {kg.g.value(row.w, KZ.sourceRow)}"))

    def _predicted_region(self, r: Retrieval, v):
        name = self.kg.label(v)
        for p in self.kg.predictions:
            if p["variety"] == name:
                r.evidence.append(Evidence(
                    statement=f"PREDICTION (not a verified fact): TransE ranks {p['prediction']} as rank-{p['rank']} province for "
                              f"{name} (relative plausibility {p['relative_plausibility']}).",
                    kind="predicted", source="TransE link prediction (results/linkpred)", locator=p["relation"],
                    score=float(p["score"])))

    def breeder_varieties(self, r: Retrieval):
        kg = self.kg
        for org in r.links.entities.get("Organization", [])[:2]:
            crops = r.links.entities.get("Crop", [])
            vs = [v for v in kg.g.subjects(KZ.varietyBredBy, org) if not crops or kg.g.value(v, KZ.varietyOf) in crops]
            if not vs:
                r.gaps.append(f"no variety bred by {kg.label(org)} for the crop asked")
                continue
            names = sorted(f"{kg.label(v)} ({kg.label(kg.g.value(v, KZ.varietyOf))})" for v in vs)
            rec = next(kg.g.objects(vs[0], KZ.describedBy))
            r.evidence.append(self._ev(f"{kg.label(org)} bred {len(vs)} listed varieties: {', '.join(names[:25])}"
                                       f"{' ...' if len(names) > 25 else ''}.",
                                       [(vs[0], KZ.varietyBredBy, org), (vs[0], KZ.describedBy, rec), (rec, KZ.bredBy, org)],
                                       "Registered and released varieties workbook", "aggregate over variety records"))

    def _evidence_record(self, s, p, o):
        rows = self.kg.g.query(PFX + f"""SELECT ?src ?loc ?status ?ex ?page WHERE {{
            ?ev kz:evidenceSubject {iri(s)} ; kz:evidenceProperty {iri(p)} ; kz:evidenceObject {iri(o)} ;
                kz:recordOf ?src ; kz:sourceLocator ?loc ; kz:evidenceStatus ?status ; kz:excerpt ?ex .
            OPTIONAL {{ ?ev kz:evidencePage/kz:pageNumber ?page }} }}""")
        return list(rows)

    def _fact_with_source(self, r, statement, s, p, o, extra_triples=()):
        kg = self.kg
        recs = self._evidence_record(s, p, o)
        if not recs and p == OWL.sameAs:
            recs = self._evidence_record(o, p, s)
        if not recs and (s, p, o) in kg.rule_of:   # inferred fact: cite the evidence of its premises
            for a in list(kg.g.objects(s, OWL.sameAs)) + list(kg.g.subjects(OWL.sameAs, o)):
                recs += self._evidence_record(a, p, o) + self._evidence_record(s, p, a)
        src = "; ".join(sorted({f"{kg.label(x.src)}" for x in recs})) or "inferred (see rule)"
        loc = "; ".join(sorted({(f"page {x.page}" if x.page is not None else str(x.loc)) + f" [{x.status}]" for x in recs}))
        r.evidence.append(self._ev(statement, [(s, p, o), *extra_triples], src, loc))

    def _resistance(self, r, subject=None, problem=None):
        kg = self.kg
        for v, d in kg.g.subject_objects(KZ.resistantTo):
            if (subject is None or v == subject) and (problem is None or d == problem):
                self._fact_with_source(r, f"{kg.label(v)} ({kg.label(kg.g.value(v, KZ.varietyOf))}) is reported "
                                          f"resistant to {kg.label(d)} (reported claim, not a guarantee).", v, KZ.resistantTo, d)

    def crop_problems(self, r: Retrieval):
        kg = self.kg
        for crop in r.links.entities.get("Crop", [])[:3]:
            probs = list(kg.g.subjects(KZ.affectsCrop, crop))
            if not probs:
                r.gaps.append(f"the graph has no disease/pest -> {kg.label(crop)} link")
            for d in probs:
                t = "pest" if (d, RDF.type, KZ.Pest) in kg.g else "disease"
                self._fact_with_source(r, f"{kg.label(d)} ({t}) affects {kg.label(crop)}.", d, KZ.affectsCrop, crop)
            res = [v for v, d in kg.g.subject_objects(KZ.resistantTo) if kg.g.value(v, KZ.varietyOf) == crop]
            if "resistance" in r.intents:
                if res:
                    for v in res:
                        self._resistance(r, subject=v)
                else:
                    r.gaps.append(f"no {kg.label(crop)} variety has a recorded disease-resistance claim in the graph")

    def problem_info(self, r: Retrieval):
        kg, E = self.kg, r.links.entities
        crops = E.get("Crop", [])
        probs = list(E.get("Disease", [])) + list(E.get("Pest", []))
        for s in E.get("Symptom", []):
            ds = list(kg.g.objects(s, KZ.symptomOf))
            if not ds:
                r.gaps.append(f"no disease is linked to the symptom '{kg.label(s)}' in the graph")
            for d in ds:
                self._fact_with_source(r, f"'{kg.label(s)}' is a recorded symptom of {kg.label(d)}.", d, KZ.hasSymptom, s,
                                       extra_triples=[(s, KZ.symptomOf, d)])
                if d not in probs:
                    probs.append(d)
            self._qa_side_notes(r, s)
        for d in probs[:4]:
            for other in kg.g.objects(d, OWL.sameAs):
                if other != d:
                    self._fact_with_source(r, f"{kg.label(d)} and {kg.label(other)} are the same disease (synonyms).",
                                           d, OWL.sameAs, other)
            for c in kg.g.objects(d, KZ.affectsCrop):
                if crops and c not in crops and len(crops) > 0 and "problems" not in r.intents:
                    continue
                self._fact_with_source(r, f"{kg.label(d)} affects {kg.label(c)}.", d, KZ.affectsCrop, c)
            for pth in kg.g.objects(d, KZ.causedBy):
                self._fact_with_source(r, f"{kg.label(d)} is caused by {kg.label(pth)}.", d, KZ.causedBy, pth)
            for s in kg.g.objects(d, KZ.hasSymptom):
                self._fact_with_source(r, f"{kg.label(d)} shows the symptom '{kg.label(s)}'.", d, KZ.hasSymptom, s)
            self._resistance(r, problem=d)
            if "resistance" in r.intents and not any(True for _ in kg.g.subjects(KZ.resistantTo, d)):
                r.gaps.append(f"no variety has a recorded resistance claim for {kg.label(d)}")
            if "pathogen" in r.intents and not any(True for _ in kg.g.objects(d, KZ.causedBy)):
                r.gaps.append(f"no pathogen is recorded for {kg.label(d)}")
        for pth in E.get("Pathogen", []):
            for d in kg.g.subjects(KZ.causedBy, pth):
                self._fact_with_source(r, f"{kg.label(pth)} causes {kg.label(d)}.", d, KZ.causedBy, pth)

    def province_zones(self, r: Retrieval):
        kg = self.kg
        for p in r.links.entities.get("Province", []):
            for z in self._province_zones([p]):
                r.evidence.append(self._ev(f"Agro-ecological zone {kg.label(z)} is located in {kg.label(p)}.",
                                           [(z, KZ.locatedIn, p)], "data/curated/zone_province.csv",
                                           str(kg.g.value(z, KZ.mappingBasis) or "")))

    def control(self, r: Retrieval):
        kg = self.kg
        probs = r.links.entities.get("Disease", []) + r.links.entities.get("Pest", [])
        found = [(p, m) for p in probs for m in kg.g.objects(p, KZ.controlledBy)]
        if not found:
            r.gaps.append("the graph contains NO verified control measure, pesticide product, active ingredient, dose or "
                          "growth-stage permission (no Pakistan pesticide-registration source is loaded)")
        for d in probs or r.links.entities.get("Crop", []):
            self._qa_side_notes(r, d)

    def _qa_side_notes(self, r: Retrieval, node):
        """Unvalidated Q&A records are shown to the user as context, never given to the LLM as facts."""
        kg = self.kg
        crops = r.links.entities.get("Crop", [])
        rows = kg.g.query(PFX + f"""SELECT ?qa WHERE {{ ?qa a kz:QAPair ; kz:mentionsEntity {iri(node)} .
                  {('?qa kz:mentionsCrop ' + iri(crops[0]) + ' .') if crops and crops[0] != node else ''} }} LIMIT 3""")
        for row in rows:
            rec = next((t for t in kg.text_rows if t["iri"] == str(row.qa)), None)
            if rec:
                r.side_notes.append({"iri": rec["iri"], "text": rec["text"][:300], "status": rec["status"],
                                     "flags": rec["flags"], "locator": rec["locator"]})

    def observations(self, r: Retrieval):
        """Numeric indicators manually transcribed from report pages (kz:NumericObservation)."""
        kg = self.kg
        qt = set(norm(r.question).split())
        rows = self._run(r, "numeric_observations", """SELECT ?o ?metric ?val ?unit ?period ?loc ?src ?page WHERE {
            ?o a kz:NumericObservation ; kz:metric ?metric ; kz:numericValue ?val ; kz:recordOf ?src .
            OPTIONAL { ?o kz:unit ?unit } OPTIONAL { ?o kz:period ?period } OPTIONAL { ?o kz:observationLocation ?loc }
            OPTIONAL { ?o kz:sourceLocator ?page } }""")
        for row in rows:
            mt = set(norm(row.metric).split()) - {"of", "in", "the"}
            if mt and len(mt & qt) / len(mt) >= 0.6:
                r.evidence.append(self._ev(
                    f"{row.metric} = {row.val} {row.unit or ''} ({row.period or ''}, {kg.label(row.loc) if row.loc else ''}).",
                    [(row.o, KZ.metric, row.metric), (row.o, KZ.numericValue, row.val)], kg.label(row.src),
                    str(row.o).rsplit("/", 1)[-1]))

    # ------------------------------------------------------------------ text fallback (BM25)
    def text_search(self, r: Retrieval, k: int = 4):
        if self._bm25 is None:
            docs = [(i, norm(t["text"]).split()) for i, t in enumerate(self.kg.text_rows) if t["kind"] == "pdf"]
            df = Counter(w for _, toks in docs for w in set(toks))
            avg = sum(len(t) for _, t in docs) / max(1, len(docs))
            self._bm25 = (docs, df, avg)
        docs, df, avg = self._bm25
        stop = {"what", "which", "the", "is", "are", "in", "of", "a", "and", "for", "to", "how", "do", "does", "i",
                "my", "on", "can", "pakistan", "should", "with", "when", "who", "where"}
        terms = [w for w in norm(r.question).split() if w not in stop and len(w) > 2]
        if not terms:
            return
        N, scores = len(docs), []
        for i, toks in docs:
            tf = Counter(toks)
            s = 0.0
            for w in terms:
                if w in tf:
                    idf = math.log(1 + (N - df[w] + 0.5) / (df[w] + 0.5))
                    s += idf * tf[w] * 2.2 / (tf[w] + 1.2 * (0.25 + 0.75 * len(toks) / avg))
            if s > 0:
                scores.append((s, i))
        scores.sort(reverse=True)
        best = scores[0][0] if scores else 0
        coverage = lambda i: len({w for w in terms if w in self.kg.text_rows[i]["text"].lower()}) / len(terms)
        must = [self.kg.label(e).lower() for es in r.links.entities.values() for e in es[:1]]
        for s, i in scores[:k]:
            t = self.kg.text_rows[i]
            if s < 0.5 * best or coverage(i) < 0.5 or not all(m in t["text"].lower() for m in must):
                continue
            r.evidence.append(Evidence(statement=f"Source passage: \"{t['text'][:600]}\"", kind="source-text",
                                       source=t["source"], locator=t["locator"], score=round(s, 2)))
        r.queries.append({"template": "bm25_pdf_passages", "sparql": f"(keyword search over {N} PDF passages: {terms})"})
