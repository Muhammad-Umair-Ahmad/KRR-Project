import {JSDOM} from 'jsdom';
import {readFileSync} from 'node:fs';
import {describe,expect,it} from 'vitest';
const html=readFileSync(new URL('../../../static/index.html',import.meta.url),'utf8');
const chrome=readFileSync(new URL('../../../static/lab.js',import.meta.url),'utf8');
const app=readFileSync(new URL('../../../static/app.js',import.meta.url),'utf8');
function setup(){
 const dom=new JSDOM(html,{url:'http://localhost/explorer',runScripts:'outside-only'});
 dom.window.fetch=()=>new Promise(()=>{});
 Object.defineProperty(dom.window.HTMLDialogElement.prototype,'showModal',{value:function(this:HTMLDialogElement){this.setAttribute('open','');},configurable:true});
 Object.defineProperty(dom.window.HTMLDialogElement.prototype,'close',{value:function(this:HTMLDialogElement){this.removeAttribute('open');this.dispatchEvent(new dom.window.Event('close'));},configurable:true});
 dom.window.eval(chrome);dom.window.eval(app);
 return dom;
}
function render(dom:JSDOM,data:unknown){
 const api=(dom.window as unknown as {researchLab:{renderOverview:(data:unknown)=>string}}).researchLab;
 const container=dom.window.document.createElement('div');container.innerHTML=api.renderOverview(data);return container;
}
describe('updated research overview',()=>{
 it('shows supplied live counts, saved checks and honest first-pass model scores',()=>{
  const dom=setup();try{
   const content=render(dom,{llm:'test-model',stats:{explicit_triples:198356,inferred_triples:62038},classes:{Crop:99,AdvisoryClaim:40,TreatmentAuthorization:0},validation:{shacl_conforms:false,hermit_consistent:true,functional_properties_are_simple:true,disjointness_violations:0,functional_violations:0},eval:{model:'test-model',question_set:'questions.yaml',n:10,correct_A_auto:0,correct_B_auto:3}});
   expect(content.textContent).toContain('198,356');expect(content.textContent).toContain('Violations found');expect(content.textContent).toContain('Consistent');expect(content.textContent).toContain('Human review pending');expect(content.textContent).toContain('0 treatment authorization records loaded');
   const scores=[...content.querySelectorAll('.lab-comparison-scores strong')].map(node=>node.textContent?.replace(/\s+/g,' ').trim());expect(scores).toEqual(['0 / 10','3 / 10']);
  }finally{dom.window.close();}
 });
 it('does not fabricate a passing validation report when evidence is missing',()=>{
  const dom=setup();try{const content=render(dom,{stats:{},classes:{}});expect(content.textContent).toContain('No saved validation report');expect(content.querySelector('.lab-check')).toBeNull();expect(content.querySelector('.lab-metric strong')?.textContent).toBe('—');}finally{dom.window.close();}
 });
 it('switches tools from the mobile menu and restores focus after Escape',()=>{
  const dom=setup();try{
   const document=dom.window.document;const trigger=document.getElementById('lab-menu-trigger') as HTMLButtonElement,menu=document.getElementById('lab-menu') as HTMLDialogElement;
   trigger.click();expect(menu.open).toBe(true);expect(trigger.getAttribute('aria-expanded')).toBe('true');expect(document.activeElement).toBe(document.getElementById('lab-menu-close'));
   menu.dispatchEvent(new dom.window.KeyboardEvent('keydown',{key:'Escape',bubbles:true}));expect(menu.open).toBe(false);expect(document.activeElement).toBe(trigger);
   trigger.click();(document.querySelector('.lab-mobile-tools [data-lab-view="planner"]') as HTMLElement).click();expect(menu.open).toBe(false);expect(document.getElementById('view-planner')?.hidden).toBe(false);expect(document.getElementById('lab-location')?.textContent).toBe('Sowing planner');expect(document.activeElement?.tagName).toBe('H1');
  }finally{dom.window.close();}
 });
 it('supports vertical keyboard movement in the research tool list',()=>{
  const dom=setup();try{const tabs=[...dom.window.document.querySelectorAll<HTMLButtonElement>('.tabs button')];tabs[0].focus();tabs[0].dispatchEvent(new dom.window.KeyboardEvent('keydown',{key:'ArrowDown',bubbles:true}));expect(dom.window.document.activeElement).toBe(tabs[1]);expect(tabs[1].getAttribute('aria-selected')).toBe('true');}finally{dom.window.close();}
 });
});
