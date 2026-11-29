import {describe,expect,it} from 'vitest';
import {dropAt,growthAt,seeded} from './growthTimeline';
describe('reversible soil-to-harvest choreography',()=>{
 it('addresses each lifecycle phase at the requested fifth of the scroll',()=>{
  expect([.1,.3,.5,.7,.9].map(p=>growthAt(p).stage)).toEqual([0,1,2,3,4]);
  expect(growthAt(0).sprout).toBe(0);expect(growthAt(.39).seed).toBe(0);expect(growthAt(.6).sprout).toBe(1);
  expect(growthAt(1).branches).toBe(1);expect(growthAt(1).harvest).toBe(1);
 });
 it('returns exactly the same geometry-driving values when scrolling backward',()=>{
  const positions=Array.from({length:101},(_,i)=>i/100);const forward=positions.map(growthAt);
  const backward=[...positions].reverse().map(growthAt).reverse();expect(backward).toEqual(forward);
  expect(growthAt(0).harvest).toBe(0);expect(growthAt(.4).branches).toBe(0);
 });
 it('opens and closes the seed depression within the planting phase',()=>{
  expect(growthAt(.2).hole).toBe(0);expect(growthAt(.33).hole).toBe(1);expect(growthAt(.4).hole).toBe(0);
  expect(growthAt(.215).seedDrop).toBe(0);expect(growthAt(.32).seedDrop).toBe(1);
 });
 it('addresses falling droplets and splashes without time-integrated physics',()=>{
  for(let i=0;i<12;i++){const birth=.405+i*.009;expect(dropAt(birth+.02,i).fall).toBe(true);expect(dropAt(birth+.061,i).splash).toBe(true);expect(dropAt(.61,i).fall).toBe(false);}
 });
 it('is finite, bounded and reproducible at every sampled position',()=>{
  for(let i=-10;i<=110;i++)for(const [key,n] of Object.entries(growthAt(i/100))){expect(Number.isFinite(n)).toBe(true);if(key!=='stage'){expect(n).toBeGreaterThanOrEqual(0);expect(n).toBeLessThanOrEqual(1);}}
  const a=seeded(2545),b=seeded(2545);expect(Array.from({length:50},a)).toEqual(Array.from({length:50},b));
 });
});
