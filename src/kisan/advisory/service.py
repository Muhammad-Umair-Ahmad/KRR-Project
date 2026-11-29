"""Session orchestration and optional, conservatively checked LLM explanation."""
from __future__ import annotations

import re
from kisan.advisory.engine import AdvisoryEngine
from kisan.advisory.store import SessionStore
from kisan.qa import prompts
from kisan.qa.kg import Evidence, norm


class AdvisoryService:
    def __init__(self, qa, store=None):
        self.qa, self.store = qa, store or SessionStore()
        self.engine = AdvisoryEngine(qa.kg)

    def create(self, context=None):
        sid,ctx=self.store.create(context)
        return {'session_id':sid,'context':ctx.to_dict(),'scope':{'crops':['Wheat','Rice','Cotton'],'provinces':['Punjab','Sindh'],'health_crops':['Wheat','Rice','Cotton','Tomato','Potato']}}

    def update(self,sid,patch):
        return {'session_id':sid,'context':self.store.update(sid,patch).to_dict()}

    def ask(self,sid,question,patch=None,generate=False):
        ctx,pending=self.store.get(sid)
        if patch:ctx=self.store.update(sid,patch)
        history=self.store.history(sid,1)
        # Resolve a short response only against the most recent outstanding question.
        if history and pending=='diagnose':
            previous=history[-1]['result'];action=previous.get('follow_up_action')
            reply=question.strip().casefold().rstrip('.!')
            state=next((state for state,words in {'present':{'yes','haan','han','ji','ji haan','haan hai','haan hain','ہاں'},'absent':{'no','nahi','nahin','nahi hai','nahi hain','نہیں'},'unknown':{'not sure','pata nahi','maloom nahi','معلوم نہیں'}}.items() if reply in words),None)
            if action and state and previous.get('context',{}).get('case_id')==ctx.case_id:
                target=action['target'];data=ctx.to_dict()
                for key in ['symptoms','absent_symptoms','uncertain_symptoms']:data[key]=[s for s in data[key] if s!=target]
                data[{'present':'symptoms','absent':'absent_symptoms','unknown':'uncertain_symptoms'}[state]].append(target)
                ctx=ctx.update(data)
        intent=self.engine.intent(question)
        if history and pending=='diagnose' and intent=='help' and len(question.split())<=8:
            previous=history[-1]['result'];field=previous.get('follow_up_field')
            if previous.get('context',{}).get('case_id')==ctx.case_id:
                unsure=question.strip().casefold() in {'not sure','pata nahi','maloom nahi','معلوم نہیں'}
                if field=='crop_age' and (unsure or re.fullmatch(r'\d+ (?:days?|weeks?|months?)(?: old)?',question.strip(),re.I)):
                    ctx=ctx.update({'crop_age':'unknown' if unsure else question.strip()})
                elif field=='plant_part' and unsure:ctx=ctx.update({'plant_part':'unknown'})
                elif field=='onset' and (unsure or re.search(r'\d|yesterday|today|kal|aaj',question,re.I)):
                    ctx=ctx.update({'onset':'unknown' if unsure else question.strip()})

        if intent=='explain' and history and history[-1]['result'].get('context',{}).get('case_id')==ctx.case_id:
            result=history[-1]['result'].copy()
            result['question']=question
            result['answer']='The previous decision used the following source-backed criteria.\n'+self.engine.render(result)
        else:
            # A short reply to a follow-up (e.g. "Punjab" or "flowering") resumes
            # the pending workflow. Arbitrary long questions do not inherit an intent.
            resumed=pending if len(question.split())<=6 else ''
            result=self.engine.evaluate(question,ctx,resumed,self.store.image(sid))
        self.store.update(sid,result['context'],result['intent'] if result['follow_up'] else '',trusted_case=True)
        if generate and result['evidence']:
            result['explanation']=self.explain(result)
        result['session_id']=sid
        turn=self.store.add_turn(sid,question,result)
        result['turn_id']=turn
        return result

    def explain(self,result):
        # Counts, eligibility and unit conversions are already computed by rules.
        # The model never changes a decision and cannot create a treatment record.
        ev=[Evidence(statement=e['statement'],kind=e['kind'],source=e['source'],locator=e['locator'],id=e['id']) for e in result['evidence']]
        # Keep the prompt bounded without silently dropping the primary result.
        priority={eid for c in result['candidates'] for eid in c.get('evidence_ids',[])}
        selected=sorted(ev,key=lambda e:e.id not in priority)[:24]
        user=prompts.GROUNDED_USER.format(question=result['question']+'\nExplain the computed decision; do not change it.\n'+result['answer'][:6000],
            evidence=prompts.format_evidence(selected),gaps='\n'.join(result['gaps']) or '(none)')
        try:
            text,raw=self.qa.llm.grounded(prompts.GROUNDED_SYSTEM,user,[e.id for e in selected])
        except Exception as exc:
            return {'status':'unavailable','text':'The rule-based decision is available; the language model could not explain it.',
                    'model':self.qa.llm.name,'detail':type(exc).__name__}
        # Semantic entailment cannot be certified by citation syntax. Accept only
        # exact source statements here; novel paraphrases remain in the technical
        # audit, never in the authoritative recommendation.
        known={e.id:e.statement for e in selected}
        sentences=[s.strip() for s in text.splitlines() if s.strip()]
        accepted=[]
        for sentence in sentences:
            ids=re.findall(r'\[(E\d+)\]',sentence)
            claim=re.sub(r'\[E\d+\]','',sentence).strip()
            if ids and all(i in known for i in ids) and any(norm(claim)==norm(known[i]) for i in ids):
                accepted.append(sentence)
        if not accepted:
            return {'status':'evidence_fallback','text':'\n'.join(f'{e.statement} [{e.id}]' for e in selected[:6]),
                    'model':'source evidence renderer','attempted_model':self.qa.llm.name,'raw_model_output':raw,
                    'rejected_narrative':text,'validation':'Novel model claims were not certified as entailed; the decision and original evidence are retained.'}
        return {'status':'source_matched','text':'\n'.join(accepted),'model':self.qa.llm.name,'raw_model_output':raw,
                'validation':'Displayed sentences exactly match cited source statements; no general semantic-entailment claim is made.'}
