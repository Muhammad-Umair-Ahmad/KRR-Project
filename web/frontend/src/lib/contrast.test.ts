import {readFileSync} from 'node:fs';
import {describe,expect,it} from 'vitest';
const css=readFileSync(new URL('../usability.css',import.meta.url),'utf8');
const token=(name:string)=>css.match(new RegExp(`--${name}:(#[0-9a-fA-F]{6})`))![1];
function luminance(hex:string){const values=hex.slice(1).match(/../g)!.map(v=>parseInt(v,16)/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4);return values[0]*.2126+values[1]*.7152+values[2]*.0722;}
function contrast(a:string,b:string){const x=luminance(a),y=luminance(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05);}
describe('critical reading palette',()=>{
 it('keeps primary and secondary reading text above 4.5:1 on both reading surfaces',()=>{for(const foreground of ['text-primary','text-secondary'])for(const background of ['reading-surface','source-surface'])expect(contrast(token(foreground),token(background))).toBeGreaterThanOrEqual(4.5);});
 it('keeps the keyboard focus ring distinct from the reading surface',()=>expect(contrast(token('focus-ring'),token('reading-surface'))).toBeGreaterThanOrEqual(3));
});
