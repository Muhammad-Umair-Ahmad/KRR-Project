// @vitest-environment jsdom
import {cleanup,render,screen,waitFor} from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import {afterEach,beforeEach,describe,expect,it,vi} from 'vitest';
import Assistant from './Assistant';
import {emptyContext} from '../lib/types';
const state=vi.hoisted(()=>({compact:true,send:vi.fn().mockResolvedValue(true)}));
vi.mock('../hooks/useMedia',()=>({useMedia:()=>state.compact}));
vi.mock('../hooks/useAdvisor',()=>({useAdvisor:()=>({context:emptyContext,options:null,turns:[],busy:false,ready:true,error:'',notice:'',pending:'',update:()=>{},save:async()=>true,reset:async()=>{},send:state.send})}));
vi.mock('./ChatGarden',()=>({default:()=> <div>Garden</div>}));
vi.mock('./FarmProfile',()=>({default:()=> <aside>Farm details</aside>}));
beforeEach(()=>{state.compact=true;state.send.mockClear();});afterEach(cleanup);
describe('predictable question entry',()=>{
 it('keeps Enter as a new line on mobile and sends only with the Send control',async()=>{
  const user=userEvent.setup();render(<Assistant/>);const input=screen.getByRole('textbox',{name:'Ask the Kisan Assistant'});
  expect(input.getAttribute('aria-describedby')).toBe('question-help');await user.type(input,'My wheat{enter}has yellow stripes');expect(state.send).not.toHaveBeenCalled();
  await user.click(screen.getByRole('button',{name:'Send your question'}));await waitFor(()=>expect(state.send).toHaveBeenCalledWith('My wheat\nhas yellow stripes',false,{}));
 });
 it('supports Shift+Enter for a new line and Enter to send on desktop',async()=>{
  state.compact=false;const user=userEvent.setup();render(<Assistant/>);const input=screen.getByRole('textbox',{name:'Ask the Kisan Assistant'});
  await user.type(input,'My wheat');await user.keyboard('{Shift>}{Enter}{/Shift}');await user.type(input,'has yellow stripes');expect(state.send).not.toHaveBeenCalled();await user.keyboard('{Enter}');await waitFor(()=>expect(state.send).toHaveBeenCalledWith('My wheat\nhas yellow stripes',false,{}));
 });
});
