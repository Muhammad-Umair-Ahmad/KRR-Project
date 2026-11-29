// @vitest-environment jsdom
import {cleanup,render,screen} from '@testing-library/react';
import {afterEach,beforeEach,describe,expect,it,vi} from 'vitest';
import App from './App';
vi.mock('./hooks/useMedia',()=>({useMedia:()=>false}));
vi.mock('./components/HarvestWelcome',()=>({default:()=> <section><h1>Welcome to the growing story</h1><a href="/chat">Get started</a></section>}));
vi.mock('./components/Assistant',()=>({default:()=> <section><h1>Kisan Assistant</h1><label>Your question<input id="question"/></label></section>}));
beforeEach(()=>{const values=new Map<string,string>();vi.stubGlobal('localStorage',{getItem:(key:string)=>values.get(key)??null,setItem:(key:string,value:string)=>values.set(key,value)});});
afterEach(()=>{cleanup();vi.unstubAllGlobals();window.history.replaceState({},'','/');});
describe('distinct page identities',()=>{
 it('keeps the chatbot out of the first-visit welcome page',async()=>{
  window.history.replaceState({},'','/');render(<App/>);expect(await screen.findByRole('heading',{level:1,name:'Welcome to the growing story'})).toBeTruthy();expect(screen.queryByRole('textbox')).toBeNull();expect(screen.queryByRole('banner')).toBeNull();expect(screen.queryByRole('contentinfo')).toBeNull();expect(screen.queryByRole('navigation')).toBeNull();expect(screen.getByRole('link',{name:'Get started'}).getAttribute('href')).toBe('/chat');
 });
 it('shows the intro even when the old completion preference exists',async()=>{
  localStorage.setItem('kisan-welcome-complete','1');window.history.replaceState({},'','/');render(<App/>);expect(await screen.findByRole('heading',{level:1,name:'Welcome to the growing story'})).toBeTruthy();expect(screen.queryByRole('textbox')).toBeNull();
 });
 it('loads the chat directly, with an active navigation state and replay link',async()=>{
  window.history.replaceState({},'','/chat');render(<App/>);expect(await screen.findByRole('heading',{level:1,name:'Kisan Assistant'})).toBeTruthy();expect(screen.getByRole('textbox')).toBeTruthy();expect(screen.queryByRole('banner')).toBeNull();expect(screen.queryByRole('contentinfo')).toBeNull();expect(screen.getByRole('complementary',{name:'Application sidebar'})).toBeTruthy();expect(screen.queryByText('Welcome to the growing story')).toBeNull();expect(screen.getByRole('link',{name:'Chat assistant'}).getAttribute('aria-current')).toBe('page');expect(screen.getByRole('link',{name:/Home & introduction/}).getAttribute('href')).toBe('/');
 });
});
