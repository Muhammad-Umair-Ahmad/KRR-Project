// @vitest-environment jsdom
import {cleanup,render,screen} from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import {afterEach,describe,expect,it,vi} from 'vitest';
import CropDoctorTools from './CropDoctorTools';
import DecisionMessage from './DecisionMessage';
import {emptyContext} from '../lib/types';
import type {Decision} from '../lib/types';
afterEach(()=>{cleanup();vi.unstubAllGlobals();});
describe('crop investigation ergonomics',()=>{
 it('keeps photo assistance optional and restricts uploads to supported crops',async()=>{
  const user=userEvent.setup();render(<CropDoctorTools context={{...emptyContext,crop:'Wheat'}} options={null} busy={false} update={()=>{}} upload={vi.fn()} remove={vi.fn()}/>);
  await user.click(screen.getByText('Crop check · observations & optional photo'));
  expect(screen.getByText('Select tomato or potato to add a photo. Text investigation works without one.')).toBeTruthy();expect(screen.queryByLabelText('Choose or retake a leaf photo')).toBeNull();
 });
 it('previews a file and waits for explicit submission before image inference',async()=>{
  const user=userEvent.setup(),upload=vi.fn().mockResolvedValue(undefined);vi.stubGlobal('URL',{createObjectURL:()=> 'blob:preview',revokeObjectURL:vi.fn()});
  render(<CropDoctorTools context={{...emptyContext,crop:'Tomato'}} options={{core_crops:[],core_provinces:[],zones:[],today:'',image_assistance:{ready:true,message:''}}} busy={false} update={()=>{}} upload={upload} remove={vi.fn()}/>);
  await user.click(screen.getByText('Crop check · observations & optional photo'));
  const file=new File(['test'],'leaf.png',{type:'image/png'});await user.upload(screen.getByLabelText('Choose or retake a leaf photo'),file);
  expect(upload).not.toHaveBeenCalled();expect(screen.getByAltText('Your selected crop leaf')).toBeTruthy();await user.click(screen.getByRole('button',{name:'Check this photo'}));expect(upload).toHaveBeenCalledWith(file);
 });
 it('sends the actual Roman Urdu follow-up answer and labels the assessment as uncertain',async()=>{
  const user=userEvent.setup(),select=vi.fn();
  const result={question:'Check crop',answer:'',intent:'diagnose',status:'partial',knowledge_state:'inferred',context:emptyContext,candidates:[],excluded:[],unknown:[],conflicts:[],evidence:[],follow_up:['Kya gol dairay hain?'],gaps:[],rules:[],session_id:'test',turn_id:1,trace_ttl:'',language:'ur-Latn',follow_up_action:{kind:'symptom',target:'concentric rings',question:'Kya gol dairay hain?',options:['present','absent','unknown']},explanation:{status:'not_requested',text:''}} as Decision;
  render(<DecisionMessage result={result} onSelect={select} disabled={false}/>);await user.click(screen.getByRole('button',{name:'Pata nahi'}));expect(select).toHaveBeenCalledWith({},'Pata nahi');
 });
 it('starts a fresh investigation without asking to delete earlier cases',async()=>{
  const user=userEvent.setup(),changeCase=vi.fn();render(<CropDoctorTools context={emptyContext} options={null} busy={false} update={()=>{}} upload={vi.fn()} remove={vi.fn()} changeCase={changeCase}/>);await user.click(screen.getByText('Crop check · observations & optional photo'));await user.click(screen.getByRole('button',{name:'Start a new investigation'}));expect(changeCase).toHaveBeenCalledWith();
 });
});
