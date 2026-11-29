import {afterEach,describe,expect,it,vi} from 'vitest';
import {api,ApiError,safeSourceUrl} from './api';
afterEach(()=>vi.unstubAllGlobals());
describe('API and source boundaries',()=>{
 it('accepts only http/https source links',()=>{expect(safeSourceUrl('javascript:alert(1)')).toBeNull();expect(safeSourceUrl('data:text/html,x')).toBeNull();expect(safeSourceUrl('https://fao.org/test')).toBe('https://fao.org/test');});
 it('keeps structured validation errors readable',async()=>{vi.stubGlobal('fetch',vi.fn().mockResolvedValue(new Response(JSON.stringify({detail:[{msg:'Invalid planning date'}]}),{status:422})));await expect(api('/api/context',{})).rejects.toThrow('Invalid planning date');});
 it('preserves status codes for expired sessions',async()=>{vi.stubGlobal('fetch',vi.fn().mockResolvedValue(new Response(JSON.stringify({detail:'Session not found.'}),{status:404})));try{await api('/api/session/x/history');expect.fail('Must reject');}catch(error){expect(error).toBeInstanceOf(ApiError);expect((error as ApiError).status).toBe(404);}});
});
