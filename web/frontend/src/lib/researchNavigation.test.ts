import {JSDOM} from 'jsdom';
import {readFileSync} from 'node:fs';
import {describe,expect,it} from 'vitest';
describe('research workspace keyboard navigation',()=>{
 it('supports arrow keys, Home/End, active tabs and matching panels',()=>{
  const html=readFileSync(new URL('../../../static/index.html',import.meta.url),'utf8');
  const script=readFileSync(new URL('../../../static/app.js',import.meta.url),'utf8');
  const dom=new JSDOM(html,{url:'http://localhost/explorer',runScripts:'outside-only'});
  // Keep unrelated asynchronous data loading pending; this test operates the real tab handlers.
  dom.window.fetch=()=>new Promise(()=>{});
  try{
   dom.window.eval(script);
   const tabs=[...dom.window.document.querySelectorAll<HTMLButtonElement>('.tabs button')];
   tabs[0].focus();tabs[0].dispatchEvent(new dom.window.KeyboardEvent('keydown',{key:'ArrowRight',bubbles:true}));
   expect(dom.window.document.activeElement).toBe(tabs[1]);expect(tabs[1].getAttribute('aria-selected')).toBe('true');expect(tabs[1].tabIndex).toBe(0);expect(tabs[0].tabIndex).toBe(-1);
   const panel=dom.window.document.getElementById(tabs[1].getAttribute('aria-controls')!);expect(panel?.hidden).toBe(false);expect(panel?.getAttribute('aria-labelledby')).toBe(tabs[1].id);
   tabs[1].dispatchEvent(new dom.window.KeyboardEvent('keydown',{key:'End',bubbles:true}));expect(dom.window.document.activeElement).toBe(tabs.at(-1));
   tabs.at(-1)!.dispatchEvent(new dom.window.KeyboardEvent('keydown',{key:'Home',bubbles:true}));expect(dom.window.document.activeElement).toBe(tabs[0]);
  }finally{dom.window.close();}
 });
});
