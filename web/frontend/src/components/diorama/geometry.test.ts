import {describe,expect,it} from 'vitest';
import {seedGeometry,seedSeamGeometry,waterDropGeometry} from './geometry';
describe('sculpted organic geometry',()=>{
 it('builds a closed seed with outward normals, surface color and a separate seam',()=>{
  const seed=seedGeometry(),seam=seedSeamGeometry();try{
   expect(seed.getAttribute('color').count).toBe(seed.getAttribute('position').count);
   expect(seed.getAttribute('normal').getX(8*21)).toBeGreaterThan(.7);
   seed.computeBoundingBox();expect(seed.boundingBox!.max.y-seed.boundingBox!.min.y).toBeCloseTo(.55);
   expect(seed.index!.count/3).toBeGreaterThan(500);expect(seam.attributes.position.count).toBeGreaterThan(40);
  }finally{seed.dispose();seam.dispose();}
 });
 it('keeps shaped droplets finite and small enough for mobile rendering',()=>{
  const g=waterDropGeometry();try{expect(Array.from(g.attributes.position.array).every(Number.isFinite)).toBe(true);expect(g.index!.count/3).toBeLessThan(150);}finally{g.dispose();}
 });
});
