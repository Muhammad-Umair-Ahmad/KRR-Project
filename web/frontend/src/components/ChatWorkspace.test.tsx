// @vitest-environment jsdom
import {cleanup,render,screen,waitFor} from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import {afterEach,beforeEach,describe,expect,it,vi} from 'vitest';
import ChatWorkspace from './ChatWorkspace';
const media=vi.hoisted(()=>({compact:false}));
vi.mock('../hooks/useMedia',()=>({useMedia:()=>media.compact}));
const originalShow=HTMLDialogElement.prototype.showModal,originalClose=HTMLDialogElement.prototype.close;
beforeEach(()=>{
 media.compact=false;
 Object.defineProperty(HTMLDialogElement.prototype,'showModal',{configurable:true,value:function(this:HTMLDialogElement){this.setAttribute('open','');}});
 Object.defineProperty(HTMLDialogElement.prototype,'close',{configurable:true,value:function(this:HTMLDialogElement){this.removeAttribute('open');this.dispatchEvent(new Event('close'));}});
});
afterEach(()=>{cleanup();Object.defineProperty(HTMLDialogElement.prototype,'showModal',{configurable:true,value:originalShow});Object.defineProperty(HTMLDialogElement.prototype,'close',{configurable:true,value:originalClose});});
describe('full-screen workspace navigation',()=>{
 it('keeps home and the active chat destination in the desktop sidebar',()=>{
  render(<ChatWorkspace><h1>Chat area</h1></ChatWorkspace>);
  expect(screen.getByRole('link',{name:/Home & introduction/}).getAttribute('href')).toBe('/');
  expect(screen.getByRole('link',{name:/Chat assistant/}).getAttribute('aria-current')).toBe('page');
  expect(screen.getByRole('main').textContent).toContain('Chat area');expect(screen.queryByRole('contentinfo')).toBeNull();expect(screen.queryByRole('button',{name:'Open navigation menu'})).toBeNull();
 });
 it('opens and closes the mobile menu with keyboard focus restored to its trigger',async()=>{
  media.compact=true;const user=userEvent.setup();render(<ChatWorkspace><h1>Chat area</h1></ChatWorkspace>);
  const trigger=screen.getByRole('button',{name:'Open navigation menu'});expect(trigger.getAttribute('aria-expanded')).toBe('false');
  await user.click(trigger);const menu=screen.getByRole('dialog',{name:'Navigation menu'});expect(menu.hasAttribute('open')).toBe(true);expect(trigger.getAttribute('aria-expanded')).toBe('true');expect(document.activeElement).toBe(screen.getByRole('button',{name:'Close menu'}));
  expect(screen.getByRole('link',{name:/Home & introduction/}).getAttribute('href')).toBe('/');await user.keyboard('{Escape}');
  await waitFor(()=>expect(trigger.getAttribute('aria-expanded')).toBe('false'));expect(document.activeElement).toBe(trigger);expect(screen.queryByRole('dialog',{name:'Navigation menu'})).toBeNull();
 });
});
