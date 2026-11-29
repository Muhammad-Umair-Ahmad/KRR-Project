import {afterEach,beforeEach,describe,expect,it,vi} from 'vitest';
import {completeWelcome,hasCompletedWelcome,pageFor,shouldSkipWelcome} from './navigation';
beforeEach(()=>{const values=new Map<string,string>();vi.stubGlobal('localStorage',{getItem:(key:string)=>values.get(key)??null,setItem:(key:string,value:string)=>values.set(key,value)});});
afterEach(()=>vi.unstubAllGlobals());
describe('first visit and separate chat navigation',()=>{
 it('shows the welcome on a first visit',()=>{expect(hasCompletedWelcome()).toBe(false);expect(shouldSkipWelcome('/','',false)).toBe(false);});
 it('remembers completed onboarding and lets returning visitors bypass it',()=>{completeWelcome();expect(hasCompletedWelcome()).toBe(true);expect(shouldSkipWelcome('/','',true)).toBe(true);});
 it('always allows an explicit replay and direct chat visits',()=>{expect(shouldSkipWelcome('/','?welcome=1',true)).toBe(false);expect(shouldSkipWelcome('/chat','',true)).toBe(false);expect(pageFor('/chat')).toBe('chat');expect(pageFor('/chat/')).toBe('chat');expect(pageFor('/')).toBe('welcome');});
 it('continues working when local storage is unavailable',()=>{vi.stubGlobal('localStorage',{getItem:()=>{throw Error('blocked');},setItem:()=>{throw Error('blocked');}});expect(()=>completeWelcome()).not.toThrow();expect(hasCompletedWelcome()).toBe(false);});
});
