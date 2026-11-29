import {describe,expect,it} from 'vitest';
import {pageFor} from './navigation';
describe('intro and chat are distinct destinations',()=>{
 it('always assigns the root to the intro',()=>expect(pageFor('/')).toBe('welcome'));
 it('keeps chat directly addressable',()=>{expect(pageFor('/chat')).toBe('chat');expect(pageFor('/chat/')).toBe('chat');});
});
