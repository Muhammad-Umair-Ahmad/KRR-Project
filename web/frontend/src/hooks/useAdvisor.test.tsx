// @vitest-environment jsdom
import { act,cleanup,renderHook,waitFor } from '@testing-library/react';
import { afterEach,beforeEach,describe,expect,it,vi } from 'vitest';
import {useAdvisor} from './useAdvisor';
import {emptyContext} from '../lib/types';
const id='session-12345678901234567890';
const options={core_provinces:['Punjab','Sindh'],core_crops:['Wheat','Rice','Cotton'],zones:[],today:'2026-11-29'};
function response(value:unknown,status=200){return Promise.resolve(new Response(JSON.stringify(value),{status}));}
beforeEach(()=>{const values=new Map<string,string>();vi.stubGlobal('localStorage',{getItem:(key:string)=>values.get(key)??null,setItem:(key:string,value:string)=>values.set(key,String(value)),removeItem:(key:string)=>values.delete(key),clear:()=>values.clear()});});afterEach(()=>{cleanup();vi.unstubAllGlobals();});
describe('connected farmer conversation',()=>{
 it('runs an uploaded photo through inference and adds its assessment to chat',async()=>{
  const context={...emptyContext,crop:'Tomato'};
  const image={status:'candidate',crop:'Tomato',label:'Tomato — Early blight',score:.995,message:'Unverified prediction',revision:'test'};
  const fetcher=vi.fn((path:string,init?:RequestInit)=>{
   if(path==='/api/options')return response(options);
   if(path==='/api/session')return response({session_id:id,context:JSON.parse(String(init?.body)).context});
   if(path.endsWith('/image')){expect(init?.body).toBeInstanceOf(FormData);return response(image);}
   if(path==='/api/ask'){expect(JSON.parse(String(init?.body))).toMatchObject({session_id:id,generate_explanation:true});return response({context,turn_id:4,session_id:id,image_assessment:image});}
   throw Error(path);
  });vi.stubGlobal('fetch',fetcher);
  const {result}=renderHook(useAdvisor);await waitFor(()=>expect(result.current.ready).toBe(true));act(()=>result.current.update({crop:'Tomato'}));
  await act(()=>result.current.uploadImage(new File(['leaf'],'leaf.jpg',{type:'image/jpeg'})));
  expect(result.current.image?.label).toBe(image.label);expect(result.current.turns).toHaveLength(1);expect(result.current.turns[0].result.image_assessment).toEqual(image);expect(result.current.busy).toBe(false);expect(result.current.error).toBe('');
 });
 it('retains the photo prediction when the chat assessment fails',async()=>{
  const image={status:'uncertain',crop:'Tomato',label:'Tomato leaf',score:.5,message:'Uncertain',revision:'test'};
  vi.stubGlobal('fetch',vi.fn((path:string,init?:RequestInit)=>path==='/api/options'?response(options):path==='/api/session'?response({session_id:id,context:JSON.parse(String(init?.body)).context}):path.endsWith('/image')?response(image):response({detail:'Connection failed'},502)));
  const {result}=renderHook(useAdvisor);await waitFor(()=>expect(result.current.ready).toBe(true));act(()=>result.current.update({crop:'Tomato'}));
  await act(()=>result.current.uploadImage(new File(['leaf'],'leaf.jpg',{type:'image/jpeg'})));
  expect(result.current.image).toEqual(image);expect(result.current.error).toContain('Photo prediction saved');expect(result.current.busy).toBe(false);
 });
 it('restores context and history without creating another session',async()=>{
  localStorage.setItem('kisan-farm-session',id);
  const fetcher=vi.fn((path:string)=>response(path==='/api/options'?options:{context:{...emptyContext,crop:'Rice',province:'Punjab'},turns:[]}));vi.stubGlobal('fetch',fetcher);
  const {result}=renderHook(useAdvisor);await waitFor(()=>expect(result.current.ready).toBe(true));
  expect(result.current.context.crop).toBe('Rice');expect(fetcher.mock.calls.length).toBe(2);
 });
 it('clears an expired session so a new conversation can start',async()=>{
  localStorage.setItem('kisan-farm-session',id);
  vi.stubGlobal('fetch',vi.fn((path:string)=>response(path==='/api/options'?options:{detail:'missing'},path==='/api/options'?200:404)));
  const {result}=renderHook(useAdvisor);await waitFor(()=>expect(result.current.ready).toBe(true));expect(localStorage.getItem('kisan-farm-session')).toBeNull();
 });
 it('retains the saved session during a temporary connection failure',async()=>{
  localStorage.setItem('kisan-farm-session',id);vi.stubGlobal('fetch',vi.fn((path:string)=>path==='/api/options'?response(options):Promise.reject(new Error('Connection interrupted'))));
  const {result}=renderHook(useAdvisor);await waitFor(()=>expect(result.current.error).toBe('Connection interrupted'));expect(result.current.ready).toBe(false);expect(localStorage.getItem('kisan-farm-session')).toBe(id);
 });
 it('saves context before asking and prevents duplicate concurrent sends',async()=>{
  let resolveAsk:(value:Response)=>void=()=>{};
  const askResponse=new Promise<Response>(resolve=>{resolveAsk=resolve;});
  const fetcher=vi.fn((path:string,init?:RequestInit)=>{
   if(path==='/api/options')return response(options);
   if(path==='/api/session')return response({session_id:id,context:JSON.parse(String(init?.body)).context});
   if(path==='/api/ask')return askResponse;
   throw Error('Unexpected request '+path);
  });vi.stubGlobal('fetch',fetcher);
  const {result}=renderHook(useAdvisor);await waitFor(()=>expect(result.current.ready).toBe(true));
  act(()=>result.current.update({province:'Punjab'}));
  let pending:Promise<boolean>;
  act(()=>{pending=result.current.send('What can I grow?');});
  await waitFor(()=>expect(fetcher.mock.calls.some(([path])=>path==='/api/ask')).toBe(true));
  expect(await result.current.send('Duplicate')).toBe(false);
  const context={...emptyContext,province:'Punjab',date:options.today};
  await act(async()=>{resolveAsk(new Response(JSON.stringify({context,question:'What can I grow?',session_id:id,turn_id:1})));await pending;});
  expect(result.current.turns).toHaveLength(1);expect(result.current.busy).toBe(false);expect(localStorage.getItem('kisan-farm-session')).toBe(id);
  const payload=JSON.parse(String(fetcher.mock.calls.find(([path])=>path==='/api/ask')?.[1]?.body));expect(payload.generate_explanation).toBe(false);
 });
 it('clears dependent health context when crop changes',async()=>{
  vi.stubGlobal('fetch',vi.fn(()=>response(options)));const {result}=renderHook(useAdvisor);await waitFor(()=>expect(result.current.ready).toBe(true));
  act(()=>result.current.update({crop:'Wheat',symptoms:['yellow stripes'],variety:'AS-2002'}));act(()=>result.current.update({crop:'Rice'}));
  expect(result.current.context.symptoms).toEqual([]);expect(result.current.context.variety).toBe('');
 });
 it('resets server state before clearing the browser session',async()=>{
  localStorage.setItem('kisan-farm-session',id);
  const fetcher=vi.fn((path:string,init?:RequestInit)=>path==='/api/options'?response(options):init?.method==='DELETE'?response({deleted:true}):response({context:{...emptyContext,crop:'Rice'},turns:[]}));vi.stubGlobal('fetch',fetcher);
  const {result}=renderHook(useAdvisor);await waitFor(()=>expect(result.current.ready).toBe(true));await act(()=>result.current.reset());
  expect(localStorage.getItem('kisan-farm-session')).toBeNull();expect(result.current.context.crop).toBe('');expect(fetcher.mock.calls.some(([,init])=>init?.method==='DELETE')).toBe(true);
 });
});
