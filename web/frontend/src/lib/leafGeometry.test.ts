import { describe, expect, it } from 'vitest';
import { leafPoint, makeLeafGeometry, makeMidribGeometry, makeVeinGeometry } from './leafGeometry';
describe('procedural botanical model',()=>{
  it('keeps the entire scene well below the 15k triangle budget',()=>{
    const geometries=[makeLeafGeometry(),makeMidribGeometry(),...Array.from({length:9},(_,i)=>[makeVeinGeometry(.12+i*.079,-1),makeVeinGeometry(.12+i*.079,1)]).flat()];
    const triangles=geometries.reduce((sum,g)=>sum+(g.index?.count||g.attributes.position.count)/3,0)+100;
    expect(triangles).toBeLessThan(5000);
    for(const geometry of geometries){
      expect(geometry.morphAttributes.position![0].count).toBe(geometry.attributes.position.count);
      expect(geometry.morphAttributes.normal![0].count).toBe(geometry.attributes.normal.count);
      expect([...geometry.attributes.position.array,...geometry.morphAttributes.position![0].array].every(Number.isFinite)).toBe(true);
      geometry.dispose();
    }
  });
  it('folds along its midrib and unfurls symmetrically',()=>{
    const left=leafPoint(.5,-1),right=leafPoint(.5,1),folded=leafPoint(.5,1,true);
    expect(left.x).toBeCloseTo(-right.x);expect(folded.x).toBeLessThan(right.x*.2);expect(folded.z).toBeGreaterThan(right.z);
  });
});
