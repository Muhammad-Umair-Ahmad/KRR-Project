import { useCallback, useEffect, useRef, useState } from 'react';
import { api, ApiError, sessionId } from '../lib/api';
import { emptyContext } from '../lib/types';
import type { FarmContext, Options, Turn, Decision } from '../lib/types';
export function useAdvisor() {
  const [context,setContext]=useState<FarmContext>(emptyContext);const [options,setOptions]=useState<Options|null>(null);
  const [turns,setTurns]=useState<Turn[]>([]);const [busy,setBusy]=useState(false);const [ready,setReady]=useState(false);
  const [error,setError]=useState('');const [notice,setNotice]=useState('');const [pending,setPending]=useState('');
  const sid=useRef<string|null>(null);const working=useRef(false);
  useEffect(()=>{let active=true;
    async function initialize(){
      try {
        const opts=await api<Options>('/api/options');if(!active)return;setOptions(opts);
        setContext({...emptyContext,date:opts.today});
        const stored=sessionId.get();
        if(stored){
          try {const saved=await api<{context:FarmContext;turns:Turn[]}>(`/api/session/${encodeURIComponent(stored)}/history`);if(!active)return;sid.current=stored;setContext(saved.context);setTurns(saved.turns);setNotice('Your saved farm conversation is ready.');}
          catch(err){if(err instanceof ApiError&&err.status===404){sessionId.set(null);}else throw err;}
        }
        if(active)setReady(true);
      }catch(err){if(active)setError(err instanceof Error?err.message:'The advisor is unavailable.');}
    }
    void initialize();return()=>{active=false;};
  },[]);
  const update=useCallback((patch: Partial<FarmContext>)=>{
    setContext(previous=>{
      const value={...previous,...patch};
      if(patch.crop!==undefined&&patch.crop!==previous.crop)Object.assign(value,{variety:'',stage:'',plant_part:'',symptoms:[],problem:'',resistance_target:''},patch);
      if(patch.province!==undefined&&patch.province!==previous.province)Object.assign(value,{zone:'',district:''},patch);
      return value;
    });setNotice('');
  },[]);
  async function persist(value: FarmContext) {
    const result=await api<{session_id:string;context:FarmContext}>(sid.current?'/api/context':'/api/session',sid.current?{session_id:sid.current,context:value}:{context:value});
    sid.current=result.session_id;sessionId.set(result.session_id);setContext(result.context);return result.session_id;
  }
  async function save(){
    if(working.current||!ready)return false;working.current=true;setBusy(true);setError('');
    try{await persist(context);setNotice('Farm context saved on this device’s local server.');return true;}
    catch(err){setError(err instanceof Error?err.message:'Could not save your context.');return false;}
    finally{working.current=false;setBusy(false);}
  }
  async function send(question: string,generate=false,patch: Partial<FarmContext>={}) {
    if(working.current||!ready||!question.trim())return false;
    working.current=true;setBusy(true);setPending(question);setError('');setNotice('');
    try {
      let value={...context,...patch};
      if(patch.crop!==undefined&&patch.crop!==context.crop)value={...value,variety:'',stage:'',plant_part:'',symptoms:[],problem:'',resistance_target:'',...patch};
      const id=await persist(value);
      const result=await api<Decision>('/api/ask',{question:question.trim(),session_id:id,mode:'grounded',generate_explanation:generate});
      setContext(result.context);setTurns(previous=>[...previous,{turn_id:result.turn_id,question:question.trim(),result,created_at:new Date().toISOString()}]);
      return true;
    }catch(err){setError(err instanceof Error?err.message:'Your question could not be answered. Try again.');return false;}
    finally{working.current=false;setBusy(false);setPending('');}
  }
  async function reset(){
    if(working.current||!ready)return;working.current=true;setBusy(true);setError('');
    try{if(sid.current)await api(`/api/session/${encodeURIComponent(sid.current)}`,undefined,'DELETE');sid.current=null;sessionId.set(null);setTurns([]);setContext({...emptyContext,date:options?.today||''});setNotice('A fresh start. Your previous local session has been removed.');}
    catch(err){setError(err instanceof Error?err.message:'Could not reset the conversation.');}
    finally{working.current=false;setBusy(false);}
  }
  return {context,options,turns,busy,ready,error,notice,pending,update,save,send,reset};
}
