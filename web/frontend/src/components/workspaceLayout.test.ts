import {JSDOM} from 'jsdom';
import {readFileSync} from 'node:fs';
import {describe,expect,it} from 'vitest';
const css=readFileSync(new URL('../workspace.css',import.meta.url),'utf8');
function workspace(){
 const dom=new JSDOM(`<html><head></head><body><div class="page-chat"><div class="chat-workspace"><aside></aside><main><section class="fullscreen-assistant"><div class="assistant-layout"><div class="chat-panel"><div class="chat-transcript">${'<p>A long source-backed answer.</p>'.repeat(40)}</div><div class="composer-area">Question entry</div></div></div></section></main></div></div></body></html>`);
 const legacy=dom.window.document.createElement('style');legacy.textContent='.assistant-layout{align-items:start}';dom.window.document.head.append(legacy);
 const style=dom.window.document.createElement('style');style.textContent=css;dom.window.document.head.append(style);return dom;
}
describe('full-screen conversation layout boundaries',()=>{
 it('overrides landing-page alignment so the chat fills the available pane',()=>{
  const dom=workspace();try{const layout=dom.window.getComputedStyle(dom.window.document.querySelector('.assistant-layout')!);expect(layout.alignItems).toBe('stretch');const pane=dom.window.getComputedStyle(dom.window.document.querySelector('.chat-panel')!);expect(pane.height).toBe('100%');expect(pane.maxHeight).toBe('100%');}finally{dom.window.close();}
 });
 it('constrains the grid and gives long answers their own scroll region',()=>{
  const dom=workspace();try{const computed=(selector:string)=>dom.window.getComputedStyle(dom.window.document.querySelector(selector)!);expect(computed('.chat-workspace').gridTemplateRows).toBe('minmax(0,1fr)');expect(computed('.chat-transcript').overflowY).toBe('auto');expect(parseFloat(computed('.chat-transcript').minHeight)).toBe(0);expect(computed('.composer-area').flexShrink).toBe('0');}finally{dom.window.close();}
 });
});
