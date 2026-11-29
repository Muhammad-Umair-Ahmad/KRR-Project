// @vitest-environment jsdom
import {cleanup,render,screen} from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import {afterEach,describe,expect,it,vi} from 'vitest';
import DecisionMessage from './DecisionMessage';
import {emptyContext} from '../lib/types';
import type {Decision} from '../lib/types';
afterEach(()=>{cleanup();vi.unstubAllGlobals();});
function decision():Decision{return {question:'What can I grow?',answer:'Rice',intent:'crops',status:'complete',knowledge_state:'inferred',context:emptyContext,candidates:[{name:'Rice',state:'candidate',reason:'The loaded sowing window matches.',evidence_ids:['E1'],rule:'CR-01'}],excluded:[],unknown:[],conflicts:[],evidence:[{id:'E1',statement:'Rice calendar row for June.',kind:'explicit',source:'Crop calendar',source_uri:'https://example.org/calendar',locator:'row 8',url:'https://example.org/calendar',triples:[]}],follow_up:[],gaps:[],rules:[],session_id:'session-12345678901234567890',turn_id:7,trace_ttl:'',explanation:{status:'not_requested',text:''}};}
describe('source-backed conversation messages',()=>{
 it('opens the actual cited record instead of fabricated preview content',async()=>{
  const user=userEvent.setup();render(<DecisionMessage result={decision()} onSelect={()=>{}} disabled={false}/>);
  expect(screen.queryByText('Rice calendar row for June.')).toBeNull();await user.click(screen.getByRole('button',{name:'Read source E1'}));
  expect(await screen.findByText('Rice calendar row for June.')).toBeTruthy();expect(screen.getByRole('link',{name:/Read original source/}).getAttribute('href')).toBe('https://example.org/calendar');
 });
 it('passes a chosen crop to the connected variety workflow',async()=>{
  const select=vi.fn();const user=userEvent.setup();render(<DecisionMessage result={decision()} onSelect={select} disabled={false}/>);
  await user.click(screen.getByRole('button',{name:/Explore varieties/}));expect(select).toHaveBeenCalledWith({crop:'Rice'},'Which varieties match my farm?');
  await user.click(screen.getByText('Technical details & reasoning'));
  expect(screen.getByRole('link',{name:/Download decision RDF/}).getAttribute('href')).toContain('/trace/7');
 });
});
