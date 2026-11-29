// @vitest-environment jsdom
import {cleanup,render,screen,within} from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import {afterEach,describe,expect,it,vi} from 'vitest';
import DecisionMessage from './DecisionMessage';
import {emptyContext} from '../lib/types';
import type {Decision} from '../lib/types';
afterEach(()=>{cleanup();vi.unstubAllGlobals();});
function decision():Decision{return {question:'What can I grow?',answer:'Rice',intent:'crops',status:'complete',knowledge_state:'inferred',context:emptyContext,candidates:[{name:'Rice',state:'candidate',reason:'The loaded sowing window matches.',evidence_ids:['E1'],rule:'CR-01'}],excluded:[],unknown:[],conflicts:[],evidence:[{id:'E1',statement:'Rice calendar row for June.',kind:'explicit',source:'Crop calendar',source_uri:'https://example.org/calendar',locator:'row 8',url:'https://example.org/calendar',triples:[]}],follow_up:[],gaps:[],rules:[],session_id:'session-12345678901234567890',turn_id:7,trace_ttl:'',explanation:{status:'not_requested',text:''}};}
describe('source-backed conversation messages',()=>{
 it('formats Markdown and connects inline citations to the real evidence panel',async()=>{
  const r=decision();r.conversation={status:'generated',mode:'graph_and_general',model:'test',text:'## Planting guidance\n\n1. **Rice** matches the calendar. [E1]\n2. Check *irrigation*.\n\n| Crop | Evidence |\n| --- | --- |\n| Rice | Calendar |\n\nUse `June 7` for this query.'};
  const user=userEvent.setup();render(<DecisionMessage result={r} onSelect={()=>{}} disabled={false}/>);
  const answer=within(screen.getByRole('region',{name:'AI answer'}));
  expect(answer.getByRole('heading',{name:'Planting guidance'})).toBeTruthy();expect(answer.getByRole('list').tagName).toBe('OL');
  expect(answer.getByText('Rice',{selector:'strong'})).toBeTruthy();expect(answer.getByRole('table')).toBeTruthy();expect(answer.getByText('June 7',{selector:'code'})).toBeTruthy();
  await user.click(answer.getByRole('button',{name:'Read source E1'}));expect(await screen.findByText('Rice calendar row for June.')).toBeTruthy();
 });
 it('does not execute raw HTML or unsafe links, or turn code into citation buttons',()=>{
  const r=decision();r.conversation={status:'generated',mode:'general',model:'test',text:'<script>alert(1)</script>\n\n[Unsafe](javascript:alert)\n\n`[E1]`\n\n[E999]\n\n![Leaf](https://example.org/tracker.png)'};
  render(<DecisionMessage result={r} onSelect={()=>{}} disabled={false}/>);
  const answer=screen.getByRole('region',{name:'AI answer'});
  expect(answer.querySelector('script')).toBeNull();expect(answer.querySelector('a')).toBeNull();expect(answer.querySelector('img')).toBeNull();expect(within(answer).queryByRole('button',{name:'Read source E1'})).toBeNull();expect(within(answer).getByText('[E999]')).toBeTruthy();
 });
 it('shows the actual photo result separately from graph evidence even without an LLM',()=>{
  const r=decision();r.image_assessment={status:'crop_mismatch',crop:'Potato',selected_crop:'Tomato',label:'Potato — Early blight',score:.997,message:'Experimental prediction',revision:'test'};
  render(<DecisionMessage result={r} onSelect={()=>{}} disabled={false}/>);
  expect(screen.getByRole('region',{name:'Photo model result'})).toBeTruthy();expect(screen.getByText('Potato — Early blight')).toBeTruthy();expect(screen.getByText(/crop differs from your selected crop/)).toBeTruthy();
 });
 it('asks for missing context without claiming the graph has no evidence',()=>{
  const r=decision();r.candidates=[];r.evidence=[];r.status='needs_clarification';r.follow_up=['Which province is your farm in?'];
  render(<DecisionMessage result={r} onSelect={()=>{}} disabled={false}/>);
  expect(screen.queryByText(/doesn’t have enough evidence/)).toBeNull();expect(screen.getByText('Which province is your farm in?')).toBeTruthy();
 });
 it('shows a general model answer prominently without inventing graph candidates',()=>{
  const r=decision();r.candidates=[];r.evidence=[];r.status='needs_clarification';r.conversation={status:'generated',mode:'general',model:'test',text:'General guidance: planting depends on your climate.',notice:'Not verified by the graph.'};
  render(<DecisionMessage result={r} onSelect={()=>{}} disabled={false}/>);
  expect(screen.getByText('General guidance: planting depends on your climate.')).toBeTruthy();expect(screen.getByText('General AI guidance')).toBeTruthy();expect(screen.queryByText(/doesn’t have enough evidence/)).toBeNull();
 });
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
