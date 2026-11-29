"""Contextual, evidence-first decisions. OWL facts and application policy are distinct.

Unknown facts are never negated under the open-world assumption. Exclusion is
relative to an explicit loaded record/criterion, not a universal agronomic claim.
"""
from __future__ import annotations

import csv
import json
import re
from collections import defaultdict
from datetime import date, datetime
from decimal import Decimal
from uuid import uuid4
from zoneinfo import ZoneInfo

from rdflib import Graph, Literal, URIRef

from kisan.common import DATA_CURATED, KZ, OWL, PROV, RDF, RDFS, RES, SKOS, XSD, bind
from kisan.qa.kg import compact, norm
from kisan.qa.linker import Linker, MONTHS, MONTH_LEN, ordinal
from kisan.advisory.context import FarmContext

CORE_CROPS = ('Wheat', 'Rice', 'Cotton')
HEALTH_CROPS = CORE_CROPS + ('Tomato', 'Potato')
CORE_PROVINCES = ('Punjab', 'Sindh')
RULES = {
    'CR-01': 'A loaded crop calendar window in the selected geography covers the requested recurring date.',
    'VR-01': 'A source lists this variety for the requested crop and province or calendar zone.',
    'VR-02': 'A scoped source records the requested resistance trait; tolerance is not resistance.',
    'DX-02': 'Rank crop-specific source associations by supporting minus absent/opposing observations; image support adds at most one point. Scores are not probabilities.',
    'DX-03': 'Ask one unanswered symptom question that separates remaining source profiles; do not repeatedly ask an unknown observation.',
    'DX-01': 'The crop and observed symptom match a scoped source association; this is a differential possibility, not a diagnosis.',
    'MG-01': 'Source scope, irrigation and stage conditions match before management information is shown.',
    'TX-01': 'Treatment eligibility requires matching crop, target, stage, jurisdiction, current dates, registration and label evidence.',
    'CF-01': 'Applicable supporting and opposing claims for the same key produce conflicting evidence; do not choose one silently.',
    'UNIT-01': 'Convert kg/ha to kg/acre using exactly 0.40468564224 hectares per international acre.',
}

from kisan.advisory.vocabulary import PHRASES, CROPS, canonical, observations, has


def contains(text, phrases):
    return any((bool(re.search(r'\b' + re.escape(norm(p)) + r'\b', norm(text))) if norm(p) else has(text,p)) for p in phrases)


class EvidencePool:
    def __init__(self, kg):
        self.kg, self.items, self.keys = kg, [], {}

    def add(self, statement, triples=(), source=None, locator='', claim=None, kind=None):
        key = (statement, str(source), locator)
        if key in self.keys:return self.keys[key]
        eid = f'E{len(self.items)+1}'
        ts = [self.kg.triple(*t) for t in triples]
        inferred = sorted({t[4] for t in ts if t[3] == 'inferred'})
        g = self.kg.g
        self.items.append(dict(id=eid, statement=statement, kind=kind or ('inferred' if inferred else 'explicit'),
            source=self.kg.label(source) if source else 'Loaded knowledge graph', source_uri=str(source or ''),
            url=str(g.value(source, KZ.sourceURL) or '') if source else '', locator=locator,
            edition=str(g.value(source, KZ.sourceEdition) or 'historical source; edition unverified') if source else '',
            checked_on=str(g.value(claim, KZ.checkedOn) or '') if claim else '',
            claim_uri=str(claim or ''), rule=', '.join(inferred), score=None,
            triples=[[str(x) for x in t] for t in ts]))
        self.keys[key] = eid
        return eid


class AdvisoryEngine:
    def __init__(self, kg):
        self.kg, self.g = kg, kg.g
        self.linker = Linker(kg)
        with (DATA_CURATED / 'district_zone.csv').open() as f:self.districts = list(csv.DictReader(f))
        self.by_type = {name: sorted(set(self.g.subjects(RDF.type, KZ[name])), key=lambda n: (kg.label(n), str(n)))
                        for name in ['Crop','Province','AgroEcologicalZone','SeedVariety','Disease','Pest','AbioticDisorder','PlantHealthProblem','Symptom','AdvisoryClaim']}
        self.claims = [self._claim(n) for n in self.by_type['AdvisoryClaim']]

    def node(self, label, cls, crop=None):
        def key(value):return ''.join(c for c in str(value).casefold() if c.isalnum())
        if not key(label):return None
        matches = [n for n in (self.by_type.get('PlantHealthProblem',[]) if cls=='Disease' else self.by_type.get(cls, []))
                   if any(key(o) == key(label) for p in [RDFS.label, SKOS.altLabel] for o in self.g.objects(n,p))
                   and (crop is None or self.g.value(n, KZ.varietyOf) == crop)]
        return matches[0] if matches else None

    def _claim(self, n):
        g = self.g
        def text(p, default=''):return str(g.value(n, KZ[p]) or default)
        return dict(node=n, crop=g.value(n,KZ.claimCrop), disease=g.value(n,KZ.claimDisease),
            symptom=g.value(n,KZ.claimSymptom), variety=g.value(n,KZ.claimVariety), source=g.value(n,KZ.recordOf),
            type=text('claimType'), text=text('claimText'), key=text('claimKey'), polarity=text('claimPolarity','supports'),
            scope=text('claimScope'), irrigation=text('irrigationRequirement'), stage=text('claimGrowthStage'),
            part=text('plantPart'), strength=text('traitStrength'), locator=text('sourceLocator'),
            provinces=set(g.objects(n,KZ.appliesInProvince)), valid_from=text('validFrom')[:10], valid_until=text('validUntil')[:10],
            review=text('reviewStatus'))

    def infer_context(self, question, ctx):
        links = self.linker.link(question)
        patch = {}
        for cls,field in [('Province','province'),('Crop','crop'),('AgroEcologicalZone','zone')]:
            value=getattr(ctx,field)
            node=self.node(value,cls) if value else None
            if node:patch[field]=self.kg.label(node)
        for kind, field in [('Province','province'),('AgroEcologicalZone','zone'),('Crop','crop'),('SeedVariety','variety')]:
            values = links.entities.get(kind, [])
            if len(values) == 1:patch[field] = self.kg.label(values[0])
        if links.date:
            # Recurring calendar day; choose a real matching year for February 29.
            named_year=re.search(r'\b(20\d{2})\b',question)
            year = int(named_year.group()) if named_year else datetime.now(ZoneInfo('Asia/Karachi')).year
            iso = re.search(r'\b\d{4}-\d{2}-\d{2}\b', question)
            patch['date'] = iso.group() if iso else date(2000 if links.date[:2] == (2,29) else year, links.date[0],links.date[1]).isoformat()
            patch['planning_month']=''
        elif links.month:
            year_match=re.search(r'\b(20\d{2})\b',question)
            year=int(year_match.group()) if year_match else datetime.now(ZoneInfo('Asia/Karachi')).year
            patch.update(planning_month=f'{year:04d}-{links.month:02d}',date='')
        for row in self.districts:
            if contains(question,[row['district']]):
                patch['district'], patch['zone'] = row['district'], row['zone_label']
        if contains(question,['rainfed','barani']):patch['irrigation']='rainfed'
        elif contains(question,['irrigated','canal irrigated']):patch['irrigation']='irrigated'
        for crop,aliases in CROPS.items():
            if any(has(question,a) for a in aliases):patch['crop']=crop
        changed=patch.get('crop',ctx.crop)!=ctx.crop
        states={} if changed else {canonical(s):'present' for s in ctx.symptoms}
        if not changed:
            states.update({canonical(s):'absent' for s in ctx.absent_symptoms})
            states.update({canonical(s):'unknown' for s in ctx.uncertain_symptoms})
        states.update(observations(question))
        patch.update(symptoms=[s for s,v in states.items() if v=='present'],absent_symptoms=[s for s,v in states.items() if v=='absent'],uncertain_symptoms=[s for s,v in states.items() if v=='unknown'])
        for stage in ['nursery','sowing','seedling','tillering','vegetative','booting','heading','flowering','fruiting','ripening','harvest']:
            if contains(question,[stage]):patch['stage']=stage;break
        for part,aliases in {'leaf':['leaf','leaves','patte','پتے'],'stem':['stem','stems','tana'],'root':['root','roots','jar'],'panicle':['panicle'],'boll':['boll'],'fruit':['fruit','fruits','phal'],'tuber':['tuber','tubers']}.items():
            if contains(question,aliases):patch['plant_part']=part;break
        for spread,aliases in {'rapid':['rapid spread','spreading quickly','tezi se phail'],'one_plant':['one plant','single plant','aik poda'],'scattered':['scattered plants','few plants'],'widespread':['whole field','many plants','poora khet']}.items():
            if contains(question,aliases):patch['spread']=spread;break
        if contains(question,['severe damage','severely damaged']):patch['severity']='severe'
        onset=re.search(r'\b(?:since|for) (\d+ (?:days?|weeks?))\b',question,re.I)
        if onset:patch['onset']=onset.group(1)
        age=re.search(r'\b(\d+ (?:days?|weeks?|months?)) old\b',question,re.I)
        if age:patch['crop_age']=age.group(1)
        diseases = links.entities.get('Disease',[])
        if len(diseases)==1:
            patch['problem']=self.kg.label(diseases[0])
            if contains(question,['resist','resists','resistant','resistance','tolerant']):patch['resistance_target']=patch['problem']
        return ctx.update(patch), links.date_error

    def intent(self, question, pending=''):
        # Only references to a previous answer request its explanation. Domain
        # questions such as "why are my potato leaves yellow?" need fresh retrieval.
        if re.fullmatch(r'\s*(?:why(?: not| excluded)?|explain(?: (?:the |this |previous )?(?:decision|answer|result|recommendation))?)\s*[?.!]*\s*',question,re.I):return 'explain'
        if contains(question,['weather','forecast','market price','mandi price']):return 'unavailable'
        if contains(question,['spray','fungicide','pesticide','insecticide','active ingredient','dose']):return 'treatment'
        if contains(question,['bred','breeder','release year','registration year','who developed']):return 'variety_details'
        if contains(question,['management','manage','nonchemical','non chemical']):return 'management'
        if contains(question,['leaf photo','crop photo','investigate my photo','check my photo','uploaded photo']):return 'diagnose'
        if contains(question,['بیماری','علامات','مسئلہ','bimari','bemari','masla','bimari kya','wrong','symptom','symptoms','diagnose','which disease','what disease','yellow stripes','curled leaves','diamond shaped spots','milky ooze']) or any(contains(question,v) for v in PHRASES.values()):return 'diagnose'
        if contains(question,['fertilizer','fertiliser','urea','dap','khad']):return 'fertilizer'
        if contains(question,['irrigation','how much water','water schedule','pani','watering']):return 'irrigation'
        if contains(question,['rotation','grow after','plant after','previous crop']):return 'rotation'
        if contains(question,['kya karun','kya karoon','ilaj','manage','management','nonchemical','non chemical','what should i do','control']):return 'management'
        if contains(question,['seed rate','sowing rate','how long','maturity','harvest']):return 'calendar_details'
        if contains(question,['variety','varieties','seed variety','which seed','resistant','resistance']):return 'varieties'
        if contains(question,['sow','sown','plant','grow','calendar','bona','kasht']):return 'crops'
        return pending or 'help'

    def evaluate(self, question, context, pending='', image=None):
        ctx, date_error = self.infer_context(question, context)
        if ctx.case_id!=context.case_id:image=None
        intent = self.intent(question,pending)
        pool = EvidencePool(self.kg)
        result = dict(decision_id=uuid4().hex, question=question, context=ctx.to_dict(), intent=intent,
            status='complete', candidates=[], excluded=[], unknown=[], conflicts=[], evidence=[],
            follow_up=[], gaps=[], rules=[], knowledge_state='inferred',
            scope={'crops':list(CORE_CROPS),'health_crops':list(HEALTH_CROPS),'provinces':list(CORE_PROVINCES)},
            explanation={'status':'not_requested','text':'','model':'none'})
        if date_error:
            result['follow_up'].append('Please provide a valid calendar date (YYYY-MM-DD).')
        elif intent == 'unavailable':
            result['gaps'].append('No live weather or market-price feed is connected. Historical reports cannot answer a live query.')
        elif ctx.crop and ctx.crop not in (HEALTH_CROPS if intent in {'diagnose','management','treatment'} else CORE_CROPS):
            result['gaps'].append('This decision workflow is scoped to wheat, rice and cotton; the separate graph explorer retains other crops.')
        elif ctx.province and ctx.province not in CORE_PROVINCES:
            result['gaps'].append('This decision workflow is scoped to Punjab and Sindh; no nationwide suitability is inferred.')
        elif intent == 'crops':self.crop_candidates(ctx,result,pool)
        elif intent == 'varieties':self.variety_candidates(ctx,result,pool)
        elif intent == 'variety_details':self.variety_details(ctx,result,pool)
        elif intent == 'diagnose':
            from kisan.advisory.diagnostics import diagnose
            diagnose(self,ctx,result,pool,image)
        elif intent == 'treatment':self.treatment(ctx,result,pool)
        elif intent in {'management','fertilizer','irrigation','rotation'}:self.management(ctx,result,pool,intent)
        elif intent == 'calendar_details':self.calendar_details(ctx,result,pool,question)
        else:result['follow_up'].append('Would you like crop candidates, varieties, symptom investigation, or management information?')
        if result['follow_up'] and not result['candidates']:result['status']='needs_clarification'
        elif not result['candidates']:result['status']='insufficient'
        elif result['gaps'] or result['follow_up'] or result['unknown'] or result['conflicts']:result['status']='partial'
        result['knowledge_state']='conflicting' if result['conflicts'] else 'unknown' if not result['candidates'] else 'inferred'
        result['evidence']=pool.items
        result['rules']=[{'id':k,'description':RULES[k],'kind':'application-policy'} for k in dict.fromkeys(result['rules'])]
        result['answer']=self.render(result)
        from kisan.advisory.diagnostics import localize
        localize(result,ctx.language)
        result['trace_ttl']=self.trace(result)
        return result

    def location(self,ctx,result):
        province = self.node(ctx.province,'Province') if ctx.province else None
        zones = []
        if ctx.zone:
            z=self.node(ctx.zone,'AgroEcologicalZone')
            if z is None:result['follow_up'].append('Choose a known agro-ecological zone.');return []
            if province and (z,KZ.locatedIn,province) not in self.g:
                result['gaps'].append('The selected zone and province do not match the loaded geography.');return []
            zones=[z]
        elif ctx.district:
            rows=[r for r in self.districts if compact(r['district'])==compact(ctx.district)]
            if not rows:result['follow_up'].append('The district has no reviewed zone mapping. Please choose a province or a known zone.');return []
            zones=[self.node(r['zone_label'],'AgroEcologicalZone') for r in rows]
        elif province:
            zones=[z for z in self.by_type['AgroEcologicalZone'] if (z,KZ.locatedIn,province) in self.g]
        else:result['follow_up'].append('Which province or agro-ecological zone is your farm in?')
        if ctx.district and zones:result['gaps'].append('District aliases locate a calendar zone; the result is still zone-level, not a district-specific suitability assessment.')
        return [z for z in zones if z]

    def windows(self,crop,zones):
        return sorted([w for w in self.g.subjects(KZ.forCrop,crop)
                       if (w,RDF.type,KZ.PlantingWindow) in self.g and self.g.value(w,KZ.inZone) in zones],key=str)

    def covers(self,w,day):
        if str(self.g.value(w,KZ.allYear)).lower()=='true':return True
        so,eo=self.g.value(w,KZ.startOrdinal),self.g.value(w,KZ.endOrdinal)
        if so is None or eo is None:return None
        s,e=int(so),int(eo)
        return s<=day<=e if s<=e else day>=s or day<=e

    def window_evidence(self,w,pool):
        g=self.g;crop=g.value(w,KZ.forCrop);z=g.value(w,KZ.inZone)
        def part(a,b):
            m,d=g.value(w,a),g.value(w,b)
            return f'{d} {list(MONTHS)[int(m)-1].title()}' if m and d else 'unrecorded'
        when='all year' if str(g.value(w,KZ.allYear)).lower()=='true' else f'{part(KZ.startMonth,KZ.startDay)} to {part(KZ.endMonth,KZ.endDay)}'
        props={KZ.forCrop,KZ.inZone,KZ.startMonth,KZ.startDay,KZ.endMonth,KZ.endDay,KZ.startOrdinal,KZ.endOrdinal,KZ.allYear}
        eid=pool.add(f'The calendar lists {self.kg.label(crop)} in {self.kg.label(z)} from {when}.',
            [(w,p,o) for p,o in g.predicate_objects(w) if p in props],g.value(w,KZ.recordOf),f'calendar row {g.value(w,KZ.sourceRow)}')
        return eid

    def crop_candidates(self,ctx,result,pool):
        zones=self.location(ctx,result)
        if not ctx.date and not ctx.planning_month:result['follow_up'].append('For which date or month? You can say September, today or provide YYYY-MM-DD.')
        if not zones or not (ctx.date or ctx.planning_month):return
        if ctx.planning_month:
            month=int(ctx.planning_month[-2:])
            days=[ordinal(month,d) for d in range(1,MONTH_LEN[month-1]+1)]
        else:
            d=date.fromisoformat(ctx.date);days=[ordinal(d.month,d.day)]
        def covers_requested(w):
            values=[self.covers(w,day) for day in days]
            return True if True in values else None if None in values else False
        names=[ctx.crop] if ctx.crop else CORE_CROPS
        result['rules'].append('CR-01')
        for name in names:
            crop=self.node(name,'Crop');windows=self.windows(crop,zones)
            matching=[w for w in windows if covers_requested(w) is True]
            states=[covers_requested(w) for w in windows]
            ids=[self.window_evidence(w,pool) for w in (matching or windows)]
            if matching:
                result['candidates'].append(self.candidate(self.kg.label(crop),'calendar_candidate','CR-01',
                    'A source-listed window in the selected geography overlaps the requested month.' if ctx.planning_month else 'A source-listed window in the selected geography includes the requested date.',ids,
                    [{'name':'date','state':'matched','value':ctx.planning_month or ctx.date},{'name':'geography','state':'matched','value':', '.join(self.kg.label(self.g.value(w,KZ.inZone)) for w in matching)}],
                    ['Weather, soil and irrigation suitability have not been established by a calendar match.']))
            elif windows and all(s is False for s in states):
                result['excluded'].append(self.candidate(self.kg.label(crop),'excluded','CR-01',
                    'The requested date is outside the loaded matching windows. This does not prove planting is impossible.',ids))
            else:result['unknown'].append({'name':name,'state':'unknown','reason':'No complete sowing-window evidence matches the selected geography.'})
        if ctx.irrigation=='unknown':result['follow_up'].append('Is the land irrigated or rainfed? This is needed for more specific guidance.')

    @staticmethod
    def candidate(name,state,rule,reason,ids,criteria=None,limits=None):
        return dict(name=name,state=state,rule=rule,reason=reason,evidence_ids=list(dict.fromkeys(ids)),
                    criteria=criteria or [],limitations=limits or [])

    def applicable(self,claim,ctx):
        p=self.node(ctx.province,'Province') if ctx.province else None
        if not p and ctx.zone:
            z=self.node(ctx.zone,'AgroEcologicalZone')
            ps={p for p in self.g.objects(z,KZ.locatedIn) if (p,RDF.type,KZ.Province) in self.g} if z else set()
            if len(ps)==1:p=next(iter(ps))
        if claim['provinces'] and p not in claim['provinces']:return False
        if claim['irrigation'] and ctx.irrigation!=claim['irrigation']:return False
        if claim['stage'] and ctx.stage!=claim['stage']:return False
        asof=ctx.date or datetime.now(ZoneInfo('Asia/Karachi')).date().isoformat()
        return not ((claim['valid_from'] and asof<claim['valid_from']) or (claim['valid_until'] and asof>claim['valid_until']))

    def claim_evidence(self,c,pool):
        n=c['node']
        return pool.add(c['text'],[(n,p,o) for p,o in self.g.predicate_objects(n)],c['source'],c['locator'],n)

    def conflict_keys(self,claims):
        grouped=defaultdict(set)
        for c in claims:grouped[c['key']].add(c['polarity'])
        return {k for k,v in grouped.items() if {'supports','opposes'}<=v}

    def same_problem(self,a,b):
        return bool(a is not None and b is not None and (a==b or (a,OWL.sameAs,b) in self.g or (b,OWL.sameAs,a) in self.g))

    def variety_details(self,ctx,result,pool):
        if not ctx.crop or not ctx.variety:
            result['follow_up'].append('Name the crop and specific variety for breeder or historical listing details.');return
        crop=self.node(ctx.crop,'Crop');v=self.node(ctx.variety,'SeedVariety',crop)
        if v is None:result['gaps'].append('No crop-scoped variety match is available.');return
        result['rules'].append('VR-01')
        for rec in sorted(self.g.subjects(KZ.describesVariety,v),key=str):
            bits=[];triples=[(rec,KZ.describesVariety,v)]
            for p,label in [(KZ.bredBy,'breeder'),(KZ.releaseYear,'release year'),(KZ.registrationYear,'historical registration year')]:
                for value in self.g.objects(rec,p):
                    bits.append(f'{label}: {self.kg.label(value)}');triples.append((rec,p,value))
            if bits:
                statement=f'{self.kg.label(v)}: '+ '; '.join(bits)+'.'
                eid=pool.add(statement,triples,self.g.value(rec,KZ.recordOf),f'{self.g.value(rec,KZ.sheetName)} row {self.g.value(rec,KZ.sourceRow)}')
                result['candidates'].append(self.candidate(statement,'historical_record','VR-01','Read from the variety workbook; not proof of present registration or regional suitability.',[eid]))
        if not result['candidates']:result['gaps'].append('No variety-workbook details match this named variety.')

    def variety_candidates(self,ctx,result,pool):
        if not ctx.crop:result['follow_up'].append('Which crop do you want varieties for?');return
        zones=self.location(ctx,result)
        if not zones:return
        crop=self.node(ctx.crop,'Crop');province=self.node(ctx.province,'Province') if ctx.province else None
        if not province:
            ps={p for z in zones for p in self.g.objects(z,KZ.locatedIn) if (p,RDF.type,KZ.Province) in self.g}
            if len(ps)==1:province=next(iter(ps))
        varieties=set()
        listing_ids=defaultdict(list)
        calendar_ids=defaultdict(list)
        for rec in self.g.subjects(KZ.forCrop,crop):
            if (rec,RDF.type,KZ.VarietyRecord) not in self.g:continue
            if province and (rec,KZ.listedForRegion,province) not in self.g:continue
            v=self.g.value(rec,KZ.describesVariety)
            if not province and not any((v,KZ.varietyListedInZone,z) in self.g for z in zones):continue
            if (ctx.zone or ctx.district) and not any((v,KZ.varietyListedInZone,z) in self.g for z in zones):continue
            varieties.add(v)
            listing_ids[v].append((rec,province))
        for w in self.windows(crop,zones):
            for v in self.g.objects(w,KZ.listsVariety):
                varieties.add(v);calendar_ids[v].append(w)
        for c in self.claims:
            if c['crop']==crop and c['type']=='regional_listing' and self.applicable(c,ctx) and c['polarity']=='supports':varieties.add(c['variety'])
        if ctx.variety:
            selected=self.node(ctx.variety,'SeedVariety',crop)
            if selected is None:result['follow_up'].append('That variety has no crop-scoped graph match. Choose a listed variety.');return
            # Include it even if missing regional evidence so the exclusion/unknown is explicit.
            varieties={selected}
        result['rules'].append('VR-01')
        matching_windows=self.windows(crop,zones)
        day=ordinal(date.fromisoformat(ctx.date).month,date.fromisoformat(ctx.date).day) if ctx.date else None
        states=[self.covers(w,day) for w in matching_windows] if day is not None else []
        date_ok=True if True in states else False if states and all(s is False for s in states) else None
        target=self.node(ctx.resistance_target,'Disease') if ctx.resistance_target else None
        if ctx.resistance_target and target is None:
            result['gaps'].append('The requested resistance target has no known disease match.');return
        if target:result['rules'].append('VR-02')
        for v in sorted(varieties,key=self.kg.label):
            ids=[]
            # Prefer the actual variety's windows; a crop-level match must be
            # labelled as such when no variety-specific calendar record exists.
            variety_windows=calendar_ids.get(v,[])
            states=[self.covers(w,day) for w in (variety_windows or matching_windows)] if day is not None else []
            date_ok=True if True in states else False if states and all(s is False for s in states) else None
            for w in calendar_ids.get(v,[]):
                ids.append(pool.add(f'The calendar names {self.kg.label(v)} for {self.kg.label(self.g.value(w,KZ.inZone))}.',
                    [(w,KZ.listsVariety,v),(w,KZ.inZone,self.g.value(w,KZ.inZone))],self.g.value(w,KZ.recordOf),f'calendar row {self.g.value(w,KZ.sourceRow)}'))
            for rec,p in listing_ids.get(v,[]):
                triples=[(rec,KZ.describesVariety,v),(rec,KZ.forCrop,crop)]
                if p:triples.append((rec,KZ.listedForRegion,p))
                ids.append(pool.add(f'{self.kg.label(v)} is listed as a {ctx.crop} variety for {self.kg.label(p) if p else "the selected zone"}.',
                    triples,self.g.value(rec,KZ.recordOf),f'{self.g.value(rec,KZ.sheetName)} row {self.g.value(rec,KZ.sourceRow)}'))
                for breeder in self.g.objects(rec,KZ.bredBy):
                    ids.append(pool.add(f'{self.kg.label(v)} was bred by {self.kg.label(breeder)}.',
                        [(rec,KZ.describesVariety,v),(rec,KZ.bredBy,breeder)],self.g.value(rec,KZ.recordOf),f'variety workbook row {self.g.value(rec,KZ.sourceRow)}'))
            local=[c for c in self.claims if c['variety']==v and self.applicable(c,ctx)]
            for c in local:
                if c['type']=='regional_listing':ids.append(self.claim_evidence(c,pool))
            if not ids:
                result['unknown'].append({'name':self.kg.label(v),'state':'unknown','reason':'No verified regional listing matches this context.'});continue
            if day is not None and date_ok is None:
                result['unknown'].append({'name':self.kg.label(v),'state':'unknown','reason':'No complete crop window establishes a match for the requested date.'});continue
            if day is not None and date_ok is False:
                result['excluded'].append(self.candidate(self.kg.label(v),'excluded','CR-01','No loaded crop window covers this date in the selected geography.',ids));continue
            limits=['Historical listing is not proof of current registration, availability or best yield.']
            if day is not None and not variety_windows:
                limits.append('Date matching uses the crop-level calendar; a variety-specific sowing date is not established.')
            if target:
                resistance=[c for c in local if c['type']=='resistance' and self.same_problem(c['disease'],target)]
                conflicts=self.conflict_keys(resistance)
                if conflicts:
                    result['conflicts'].append(self.candidate(self.kg.label(v),'conflicting','CF-01','Applicable sources disagree on the requested trait.',[self.claim_evidence(c,pool) for c in resistance]));continue
                positive=[c for c in resistance if c['polarity']=='supports' and c['strength']=='reported_resistant']
                negative=[c for c in resistance if c['polarity']=='opposes']
                explicit=(v,KZ.resistantTo,target) in self.g
                if negative:
                    result['excluded'].append(self.candidate(self.kg.label(v),'excluded','VR-02','A matching scoped source opposes the resistance claim.',[self.claim_evidence(c,pool) for c in negative]));continue
                if not positive and not explicit:
                    result['unknown'].append({'name':self.kg.label(v),'state':'unknown','reason':'No matching recorded resistance claim; tolerance and missing evidence do not establish resistance.'});continue
                ids.extend(self.claim_evidence(c,pool) for c in positive)
                if explicit:
                    evidence_nodes=[e for e in self.g.subjects(KZ.evidenceSubject,v) if self.g.value(e,KZ.evidenceProperty)==KZ.resistantTo and self.g.value(e,KZ.evidenceObject)==target]
                    for ev in evidence_nodes:
                        ids.append(pool.add(f'{self.kg.label(v)} has a historical reported resistance claim for {self.kg.label(target)}.',[(v,KZ.resistantTo,target)],self.g.value(ev,KZ.recordOf),str(self.g.value(ev,KZ.sourceLocator) or ''),ev))
                limits.append('Recorded resistance can change with pathogen strains and is not a guarantee for this farm.')
            traits=[c for c in local if c['type']=='maturity']
            ids.extend(self.claim_evidence(c,pool) for c in traits)
            result['candidates'].append(self.candidate(self.kg.label(v),'listed_candidate','VR-02' if target else 'VR-01',
                'Matches the loaded listing and any explicitly requested recorded trait.',ids,
                [{'name':'regional listing','state':'matched'},{'name':'variety date' if variety_windows else 'crop-level date','state':'matched' if date_ok else 'not_assessed'}],limits))
        if not varieties:result['gaps'].append('No crop-scoped variety listings match the selected location.')
        if result['unknown']:result['gaps'].append('Unknown varieties are not declared unsuitable; their requested criteria lack evidence.')

    def management(self,ctx,result,pool,topic):
        if not ctx.crop:result['follow_up'].append('Which crop needs management information?');return
        crop=self.node(ctx.crop,'Crop')
        types={'nonchemical'} if topic=='management' else {topic}
        selected=[c for c in self.claims if c['crop']==crop and c['type'] in types]
        if ctx.problem:
            problem=self.node(ctx.problem,'Disease')
            selected=[c for c in selected if c['disease'] is None or self.same_problem(c['disease'],problem)]
        elif topic=='management':
            selected=[c for c in selected if c['disease'] is None]
            result['follow_up'].append('Which recorded disease or problem are you investigating? A possible cause has not been confirmed automatically.')
        applicable=[c for c in selected if self.applicable(c,ctx)]
        conflict_keys=self.conflict_keys(applicable)
        result['rules'].append('MG-01')
        for c in applicable:
            eid=self.claim_evidence(c,pool)
            if c['key'] in conflict_keys:
                result['conflicts'].append(self.candidate(c['text'],'conflicting','CF-01','Applicable supporting and opposing sources disagree.',[eid]));continue
            if c['polarity']!='supports':continue
            limits=[]
            if c['scope']=='general':limits.append('This is general guidance from a non-Pakistan or global source; local agronomic applicability is not established.')
            limits.append('Source editions and conditions must be checked with local extension advice.')
            result['candidates'].append(self.candidate(c['text'],'source_guidance','MG-01','The source scope and recorded conditions match this query.',[eid],limits=limits))
        for c in selected:
            if c in applicable:continue
            result['unknown'].append({'name':c['text'],'state':'unknown','reason':'Source geography, irrigation, stage or validity conditions are not satisfied or not supplied.'})
            if c['irrigation'] and ctx.irrigation=='unknown':result['follow_up'].append('Is the field irrigated or rainfed?')
            if c['stage'] and not ctx.stage:result['follow_up'].append('Which growth stage is the crop at?')
        if topic=='fertilizer' and not ctx.soil_test:result['follow_up'].append('Do you have a soil-test report? No farm-specific fertilizer dose is computed without soil and source conditions.')
        if not applicable:result['gaps'].append('No reviewed management record matches all supplied conditions. Missing records do not prove a practice is unsuitable.')
        if topic in {'irrigation','fertilizer'}:result['gaps'].append('These are source principles, not a numerical farm-specific water or fertilizer schedule.')
        result['follow_up']=list(dict.fromkeys(result['follow_up']))

    def treatment(self,ctx,result,pool):
        result['rules'].append('TX-01')
        required={'crop':ctx.crop,'target problem':ctx.problem,'growth stage':ctx.stage,'province':ctx.province}
        for field,value in required.items():
            if not value:result['follow_up'].append(f'What is the {field}?')
        # Absence of loaded authorization is UNKNOWN, never an OWL negation or a ban.
        records=list(self.g.subjects(RDF.type,KZ.TreatmentAuthorization))
        result['authorization_records_loaded']=len(records)
        result['gaps'].append('No treatment is eligible unless a current Pakistan registration and actual product label match the crop, target, stage, jurisdiction, dose units and waiting intervals.')
        today=datetime.now(ZoneInfo('Asia/Karachi')).date().isoformat()
        requested=ctx.date or today
        for n in records:
            get=lambda p:self.g.value(n,KZ[p])
            expected={'authorizationCrop':self.node(ctx.crop,'Crop'),'authorizationProblem':self.node(ctx.problem,'Disease'),
                      'authorizationStage':Literal(ctx.stage),'appliesInProvince':self.node(ctx.province,'Province')}
            missing=[p for p in ['registrationSource','labelSource','registrationIdentifier','productName','activeIngredientName','doseValue','doseUnit','waitingInterval','validFrom','validUntil'] if get(p) is None]
            if missing or not all(v is not None and (n,KZ[p],v) in self.g for p,v in expected.items()):
                result['unknown'].append({'name':str(get('productName') or n),'state':'unknown','reason':'Authorization evidence is incomplete or does not match all context fields.'});continue
            if not (str(get('validFrom'))[:10]<=today<=str(get('validUntil'))[:10] and str(get('validFrom'))[:10]<=requested<=str(get('validUntil'))[:10]):
                result['excluded'].append({'name':str(get('productName')),'state':'excluded','reason':'The loaded authorization does not cover the requested date.'});continue
            if str(get('reviewStatus'))!='source-checked':continue
            sources_ok=True
            for field,purpose in [('registrationSource','pesticide-registration'),('labelSource','product-label')]:
                source=get(field)
                checked=str(self.g.value(source,KZ.checkedOn) or '')
                if (source,RDF.type,KZ.SourceDocument) not in self.g or str(self.g.value(source,KZ.sourcePurpose))!=purpose or str(self.g.value(source,KZ.sourceJurisdiction))!='Pakistan' or not checked or checked[:10]>today:
                    sources_ok=False
            try:
                dose=Decimal(str(get('doseValue')))
                sources_ok=sources_ok and dose.is_finite() and dose>0
                datetime.fromisoformat(str(get('validFrom')));datetime.fromisoformat(str(get('validUntil')))
            except (ValueError,ArithmeticError):sources_ok=False
            if not sources_ok:
                result['unknown'].append({'name':str(get('productName')),'state':'unknown','reason':'Current Pakistan registration/label provenance or a valid positive dose is not established.'});continue
            eid=pool.add(f"The reviewed label record for {get('productName')} lists {get('doseValue')} {get('doseUnit')}; waiting interval: {get('waitingInterval')}.",list(self.g.triples((n,None,None))),get('labelSource'),'reviewed product label',n)
            result['candidates'].append(self.candidate(str(get('productName')),'label_record_match','TX-01','All loaded authorization criteria match; verify the actual current product label before use.',[eid]))
        if not result['candidates']:result['knowledge_state']='unknown'

    def calendar_details(self,ctx,result,pool,question):
        if not ctx.crop:result['follow_up'].append('Which crop do you want calendar details for?');return
        zones=self.location(ctx,result)
        if not zones:return
        crop=self.node(ctx.crop,'Crop')
        fields=[]
        if contains(question,['seed rate','sowing rate']):fields=[(KZ.sowingRate,KZ.sowingRateUnit,'seed rate')]
        elif contains(question,['harvest']):fields=[(KZ.harvestStart,None,'harvest start (month-day)'),(KZ.harvestEnd,None,'harvest end (month-day)')]
        else:fields=[(KZ.growingPeriod,KZ.growingPeriodUnit,'growing period')]
        result['rules'].append('CR-01')
        for w in self.windows(crop,zones):
            for p,up,label in fields:
                value=self.g.value(w,p);unit=self.g.value(w,up) if up else None
                if value is None:continue
                statement=f'{ctx.crop} in {self.kg.label(self.g.value(w,KZ.inZone))}: {label} {value} {unit or ""}.'.strip()
                eid=pool.add(statement,[(w,p,value)],self.g.value(w,KZ.recordOf),f'calendar row {self.g.value(w,KZ.sourceRow)}')
                if ctx.units=='acre' and str(unit)=='kg/ha':
                    numbers=re.findall(r'\d+(?:\.\d+)?',str(value))
                    if numbers:
                        converted=' - '.join(str((Decimal(n)*Decimal('0.40468564224')).quantize(Decimal('0.01'))) for n in numbers)
                        statement+=f' Converted: {converted} kg/acre (international acre).'
                        result['rules'].append('UNIT-01')
                result['candidates'].append(self.candidate(statement,'source_record','CR-01','Value read from the selected calendar record.',[eid]))
        if ctx.variety:
            v=self.node(ctx.variety,'SeedVariety',crop)
            for c in self.claims:
                if c['variety']==v and c['type']=='maturity' and self.applicable(c,ctx):
                    result['candidates'].append(self.candidate(c['text'],'source_record','MG-01','Source reports a variety-specific maturity value with an explicit time origin.',[self.claim_evidence(c,pool)]))
        if not result['candidates']:result['gaps'].append('No matching recorded measurement is available.')

    @staticmethod
    def render(r):
        lines=[]
        if r['candidates']:
            labels={'crops':'Calendar crop candidates','varieties':'Source-listed variety candidates','diagnose':'Possible recorded causes','treatment':'Matching reviewed label records'}
            lines.append(labels.get(r['intent'],'Source-backed information')+':')
            for c in r['candidates']:
                lines.append(f"- {c['name']}: {c['reason']} "+''.join(f'[{i}]' for i in c['evidence_ids']))
        elif r['follow_up'] and not r['gaps']:lines.append('I need a little more context to check the right records for your farm.')
        else:lines.append('The loaded knowledge does not contain enough evidence for a recommendation in this context.')
        if r['excluded']:lines.append(f"{len(r['excluded'])} candidate(s) excluded by the stated criteria; see why-not explanations.")
        if r['conflicts']:lines.append('Applicable evidence conflicts; no affected claim is accepted silently.')
        if r['gaps']:lines.extend('Missing or limited evidence: '+g for g in r['gaps'])
        if r['follow_up']:lines.extend('Follow-up: '+q for q in dict.fromkeys(r['follow_up']))
        return '\n'.join(lines)

    def trace(self,r):
        g=bind(Graph());base=f"urn:kisan:decision:{r['decision_id']}";decision=URIRef(base);ctx=URIRef(base+':context')
        cls={'crops':KZ.CropCandidate,'varieties':KZ.VarietyCandidate,'diagnose':KZ.DifferentialAssessment}.get(r['intent'],KZ.ManagementDecision)
        g.add((decision,RDF.type,cls));g.add((decision,KZ.forContext,ctx));g.add((decision,KZ.decisionStatus,Literal(r['status'])))
        g.add((ctx,RDF.type,KZ.FarmContext));g.add((ctx,KZ.contextJSON,Literal(json.dumps(r['context'],sort_keys=True))))
        g.add((ctx,KZ.evidenceStatus,Literal('user-provided')))
        for rule in r['rules']:
            node=URIRef('urn:kisan:rule:'+rule['id']);g.add((node,RDF.type,KZ.DecisionRule));g.add((node,KZ.ruleDescription,Literal(rule['description'])));g.add((decision,KZ.appliedRule,node))
        for i,c in enumerate(r['candidates']+r['excluded']+r['conflicts']):
            node=URIRef(base+f':criterion:{i}');g.add((node,RDF.type,KZ.CriterionEvaluation));g.add((decision,KZ.hasCriterion,node))
            g.add((node,KZ.criterionName,Literal(c['name'])));g.add((node,KZ.criterionStatus,Literal(c['state'])))
            for eid in c.get('evidence_ids',[]):
                ev=next(e for e in r['evidence'] if e['id']==eid);ref=URIRef(base+':'+eid)
                g.add((ref,RDF.type,KZ.SourceRecord));g.add((ref,KZ.claimText,Literal(ev['statement'])));g.add((node,KZ.supportedBy,ref))
                if ev['source_uri']:g.add((ref,KZ.recordOf,URIRef(ev['source_uri'])))
                g.add((ref,KZ.sourceLocator,Literal(ev['locator'])))
        from kisan.advisory.diagnostics import trace_case
        trace_case(g,r,decision)
        return g.serialize(format='turtle')
