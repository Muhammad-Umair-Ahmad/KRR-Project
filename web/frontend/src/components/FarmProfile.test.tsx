// @vitest-environment jsdom
import {cleanup,render,screen} from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import {afterEach,describe,expect,it,vi} from 'vitest';
import FarmProfile from './FarmProfile';
import {emptyContext} from '../lib/types';
vi.mock('../hooks/useMedia',()=>({useMedia:()=>false}));
afterEach(cleanup);
describe('preventing accidental loss of farm context',()=>{
 it('keeps clearing reversible until the explicit final action',async()=>{
  const reset=vi.fn().mockResolvedValue(undefined);const user=userEvent.setup();
  render(<FarmProfile context={emptyContext} options={null} update={()=>{}} save={async()=>true} reset={reset} disabled={false} notice=""/>);
  await user.click(screen.getByRole('button',{name:'Clear conversation & farm details'}));expect(reset).not.toHaveBeenCalled();
  expect(screen.getByRole('group',{name:'Confirm clearing your conversation'})).toBeTruthy();
  expect(document.activeElement).toBe(screen.getByRole('button',{name:'Keep conversation'}));
  await user.click(screen.getByRole('button',{name:'Keep conversation'}));expect(reset).not.toHaveBeenCalled();
  await user.click(screen.getByRole('button',{name:'Clear conversation & farm details'}));await user.click(screen.getByRole('button',{name:'Clear everything'}));expect(reset).toHaveBeenCalledTimes(1);
 });
});
