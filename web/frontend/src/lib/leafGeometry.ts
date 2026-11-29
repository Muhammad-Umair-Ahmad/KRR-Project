import * as THREE from 'three';
// The entire botanical model is procedural: roughly 4,000 triangles, no downloaded model or texture.
export const LEAF_ROWS=48, LEAF_COLUMNS=16;
export function leafPoint(t: number, side: number, folded=false): THREE.Vector3 {
  const width=Math.pow(Math.max(0,Math.sin(Math.PI*t)),.82)*.87*(.93+.07*Math.cos(t*18));
  const x=side*width;
  const y=t*4.35-2.05;
  const z=.30*Math.sin(t*Math.PI)-.17*Math.abs(side)+.32*t*t*t;
  return new THREE.Vector3(folded?x*.13:x, folded?y*.78:y, folded?z+Math.abs(x)*1.45+.7*t*t:z);
}
export function makeLeafGeometry() {
  const geometry=new THREE.BufferGeometry();const open:number[]=[],closed:number[]=[],colors:number[]=[],indices:number[]=[];
  const color=new THREE.Color();
  for(let i=0;i<=LEAF_ROWS;i++)for(let j=0;j<=LEAF_COLUMNS;j++) {
    const t=i/LEAF_ROWS,s=j/LEAF_COLUMNS*2-1;
    open.push(...leafPoint(t,s).toArray());closed.push(...leafPoint(t,s,true).toArray());
    color.set('#557b28').lerp(new THREE.Color('#a7b94d'),Math.pow(Math.abs(s),1.4)*.5+t*.12);
    colors.push(color.r,color.g,color.b);
    if(i<LEAF_ROWS&&j<LEAF_COLUMNS){const a=i*(LEAF_COLUMNS+1)+j,b=a+LEAF_COLUMNS+1;indices.push(a,b,a+1,b,b+1,a+1);}
  }
  geometry.setIndex(indices);geometry.setAttribute('position',new THREE.Float32BufferAttribute(closed,3));
  geometry.setAttribute('color',new THREE.Float32BufferAttribute(colors,3));geometry.computeVertexNormals();
  const target=new THREE.BufferGeometry();target.setIndex(indices);target.setAttribute('position',new THREE.Float32BufferAttribute(open,3));target.computeVertexNormals();
  geometry.morphAttributes.position=[target.getAttribute('position')];geometry.morphAttributes.normal=[target.getAttribute('normal')];geometry.computeBoundingSphere();
  target.dispose();return geometry;
}
function veinCurve(t: number, direction: number, folded: boolean) {
  const points=[];
  for(let i=0;i<=8;i++) {
    const p=i/8;const point=leafPoint(t+p*.12,direction*p*.88,folded);point.z+=.022;points.push(point);
  }
  return new THREE.CatmullRomCurve3(points);
}
export function makeVeinGeometry(t: number,direction: number) {
  const geometry=new THREE.TubeGeometry(veinCurve(t,direction,true),10,.011,4,false);
  const target=new THREE.TubeGeometry(veinCurve(t,direction,false),10,.011,4,false);
  geometry.morphAttributes.position=[target.getAttribute('position')];geometry.morphAttributes.normal=[target.getAttribute('normal')];target.dispose();return geometry;
}
export function makeMidribGeometry() {
  const points=(folded: boolean)=>Array.from({length:20},(_,i)=>{const p=leafPoint(i/19,0,folded);p.z+=.028;return p;});
  const geometry=new THREE.TubeGeometry(new THREE.CatmullRomCurve3(points(true)),32,.023,6,false);
  const target=new THREE.TubeGeometry(new THREE.CatmullRomCurve3(points(false)),32,.023,6,false);
  geometry.morphAttributes.position=[target.getAttribute('position')];geometry.morphAttributes.normal=[target.getAttribute('normal')];target.dispose();return geometry;
}
