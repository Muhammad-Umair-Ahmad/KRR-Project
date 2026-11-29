"""Entity linking: find crops, varieties, zones, provinces, diseases, pests, symptoms, pathogens and
breeders mentioned in a question, plus dates/months. Pure dictionary matching on the graph's own
labels and skos:altLabels, so every link points to an IRI that exists in the KG.
"""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from collections import defaultdict
from dataclasses import dataclass, field

from rdflib.namespace import RDF

from kisan.qa.kg import KG, KZ, RDFS, SKOS, compact, norm

TYPES = ["Crop", "SeedVariety", "AgroEcologicalZone", "Province", "Disease", "Pest", "Symptom", "Pathogen",
         "Organization"]
# common English / Urdu-English crop names that are not labels in the source files
CROP_SYNONYMS = {"corn": "Maize", "makai": "Maize", "gandum": "Wheat", "kapas": "Cotton", "chawal": "Rice",
                 "gram": "Chickpea", "chana": "Chickpea", "masoor": "Lentil", "moong": "Mung bean",
                 "aloo": "Potato", "pyaz": "Onion", "tamatar": "Tomato", "ganna": "Sugarcane",
                 "sarson": "Rapeseed and mustard", "canola": "Rapeseed and mustard", "paddy": "Rice"}
STOP = {"crop", "crops", "plant", "variety", "varieties", "the", "a", "in", "of", "for", "and", "is"}
MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                       "september", "october", "november", "december"], 1)}
MONTHS.update({m[:3]: i for m, i in list(MONTHS.items())})
MONTH_LEN = [31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]   # reference leap year 2000 (as in Iteration 1)


def ordinal(month: int, day: int) -> int:
    return sum(MONTH_LEN[: month - 1]) + day


@dataclass
class Links:
    entities: dict = field(default_factory=lambda: defaultdict(list))   # type -> [IRI]
    date: tuple | None = None          # (month, day, ordinal)
    month: int | None = None
    spans: list = field(default_factory=list)
    date_error: str = ""

    def first(self, t):
        return self.entities[t][0] if self.entities.get(t) else None

    def to_dict(self, kg: KG):
        d = {t: [kg.label(e) for e in v] for t, v in self.entities.items() if v}
        if self.date:
            d["date"] = f"{self.date[1]} {list(MONTHS)[self.date[0] - 1].title()} (day {self.date[2]})"
        elif self.month:
            d["month"] = list(MONTHS)[self.month - 1].title()
        return d


class Linker:
    def __init__(self, kg: KG):
        self.kg = kg
        g = kg.g
        self.lex: dict[str, list[tuple[str, object]]] = defaultdict(list)    # normalised phrase -> (type, IRI)
        self.compact_lex: dict[str, list[tuple[str, object]]] = defaultdict(list)
        for t in TYPES:
            for e in set(g.subjects(RDF.type, KZ[t])):
                names = {str(o) for o in g.objects(e, RDFS.label)} | {str(o) for o in g.objects(e, SKOS.altLabel)}
                for n in names:
                    key = norm(n)
                    if not key or key in STOP:
                        continue
                    if (t, e) not in self.lex[key]:
                        self.lex[key].append((t, e))
                    if t in ("SeedVariety", "Organization") and len(compact(n)) >= 4:
                        self.compact_lex[compact(n)].append((t, e))
                    if t == "Crop" and not key.endswith("s"):
                        self.lex[key + "s"].append((t, e))
        crops = {norm(kg.label(e)): e for e in g.subjects(RDF.type, KZ.Crop)}
        for syn, lab in CROP_SYNONYMS.items():
            if norm(lab) in crops:
                self.lex[syn].append(("Crop", crops[norm(lab)]))
        self.max_len = max(len(k.split()) for k in self.lex)

    def link(self, question: str, today: date | None = None) -> Links:
        links = Links()
        toks = norm(question).split()
        used = [False] * len(toks)
        for n in range(min(self.max_len, len(toks)), 0, -1):         # longest match first
            for i in range(len(toks) - n + 1):
                if any(used[i:i + n]):
                    continue
                phrase = " ".join(toks[i:i + n])
                hits = self.lex.get(phrase) or (self.compact_lex.get(phrase.replace(" ", "")) if n > 1 or any(c.isdigit() for c in phrase) else None)
                if not hits:
                    continue
                for t, e in hits:
                    if e not in links.entities[t]:
                        links.entities[t].append(e)
                links.spans.append(phrase)
                for j in range(i, i + n):
                    used[j] = True
        # variety names written without a separator ("cris467") or with one ("CRIS-467")
        for k, tok in enumerate(toks):
            if used[k]:
                continue
            for t, e in self.compact_lex.get(tok, []):
                if e not in links.entities[t]:
                    links.entities[t].append(e)
        self._dates(question.lower(), links, today)
        # "Sindh" names both a province and a calendar zone. An ordinary province
        # question must include all its zones, not only the zone with that name.
        provinces = {norm(self.kg.label(p)) for p in links.entities.get("Province", [])}
        if not re.search(r"\bzone\s+(?:of\s+)?sindh\b", question.lower()):
            links.entities["AgroEcologicalZone"] = [z for z in links.entities.get("AgroEcologicalZone", [])
                                                     if norm(self.kg.label(z)) not in provinces]
        # a one-word variety name that is also an ordinary word ("Red", "Ravi", "385") is accepted only
        # when its crop is named too or the question talks about a variety
        single = {p for p in links.spans if " " not in p}
        crops_named = set(links.entities.get("Crop", []))
        talks_variety = re.search(r"\bvariet|\bcultivar|\bseed\b", question.lower()) is not None
        keep = []
        for v in links.entities.get("SeedVariety", []):
            names = {norm(self.kg.label(v))}
            if names & single and self.kg.g.value(v, KZ.varietyOf) not in crops_named and not talks_variety:
                continue
            keep.append(v)
        # same variety name for several crops: keep the ones whose crop is named in the question
        if crops_named and any(self.kg.g.value(v, KZ.varietyOf) in crops_named for v in keep):
            keep = [v for v in keep if self.kg.g.value(v, KZ.varietyOf) in crops_named]
        if "SeedVariety" in links.entities:
            links.entities["SeedVariety"] = keep
        # a variety implies its crop
        for v in links.entities.get("SeedVariety", []):
            c = self.kg.g.value(v, KZ.varietyOf)
            if c is not None and c not in links.entities["Crop"]:
                links.entities["Crop"].append(c)
        return links

    @staticmethod
    def _dates(q: str, links: Links, today: date | None = None) -> None:
        iso = re.search(r"\b(\d{4})-(\d{2})-(\d{2})\b", q)
        if iso:
            try:
                d = date(*map(int, iso.groups()))
                links.date = (d.month, d.day, ordinal(d.month, d.day))
            except ValueError:
                links.date_error = "invalid date; use a real date in YYYY-MM-DD format"
            return
        if re.search(r"\btoday\b|\bnow\b|\baaj\b|\btomorrow\b", q):
            d = today or datetime.now(ZoneInfo("Asia/Karachi")).date()
            if re.search(r"\btomorrow\b", q):
                d += timedelta(days=1)
            links.date = (d.month, d.day, ordinal(d.month, d.day))
            return
        mnames = "|".join(sorted(MONTHS, key=len, reverse=True))
        m = re.search(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?({mnames})\b", q) or \
            re.search(rf"\b({mnames})\s+(\d{{1,2}})(?:st|nd|rd|th)?\b", q)
        if m:
            a, b = m.groups()
            day, mon = (int(a), MONTHS[b]) if a.isdigit() else (int(b), MONTHS[a])
            if 1 <= day <= MONTH_LEN[mon - 1]:
                links.date = (mon, day, ordinal(mon, day))
            else:
                links.date_error = "invalid day for the requested month"
            return
        m = re.search(rf"\b({mnames})\b", q)
        if m and m.group(1) not in ("may",) or (m and re.search(r"\bin may\b|\bmay\s+\d", q)):
            links.month = MONTHS[m.group(1)]
