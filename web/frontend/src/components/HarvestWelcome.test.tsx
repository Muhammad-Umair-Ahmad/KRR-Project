// @vitest-environment jsdom
import {cleanup,render,screen} from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import {afterEach,beforeEach,describe,expect,it,vi} from 'vitest';
import HarvestWelcome from './HarvestWelcome';
vi.mock('../hooks/useMedia',()=>({useMedia:()=>true}));
vi.mock('gsap',()=>({default:{registerPlugin:vi.fn()}}));
vi.mock('gsap/ScrollTrigger',()=>({ScrollTrigger:{}}));
beforeEach(()=>{vi.spyOn(HTMLCanvasElement.prototype,'getContext').mockReturnValue(null);vi.stubGlobal('IntersectionObserver',class {observe(){}disconnect(){}});});
afterEach(()=>{cleanup();vi.restoreAllMocks();vi.unstubAllGlobals();});
describe('full-screen intro flow',()=>{
 it('has no navigation bar or early chat link and reveals the chat CTA only in the final chapter',async()=>{
  const user=userEvent.setup();render(<HarvestWelcome/>);
  expect(screen.queryByRole('navigation')).toBeNull();expect(screen.queryByRole('link')).toBeNull();
  for(let i=0;i<4;i++)await user.click(screen.getByRole('button',{name:'Next chapter'}));
  expect(screen.getByRole('link',{name:'Open Kisan Assistant'}).getAttribute('href')).toBe('/chat');
  expect(screen.getAllByRole('link')).toHaveLength(1);
 });
 it('can return to an earlier chapter with keyboard controls and hide the final CTA',async()=>{
  const user=userEvent.setup();render(<HarvestWelcome/>);
  for(let i=0;i<4;i++)await user.click(screen.getByRole('button',{name:'Next chapter'}));
  screen.getByRole('button',{name:'Previous chapter'}).focus();await user.keyboard('{Enter}');
  expect(screen.queryByRole('link',{name:'Open Kisan Assistant'})).toBeNull();expect(screen.getByRole('heading',{level:1,name:'Let knowledge take root.'})).toBeTruthy();
 });
});
