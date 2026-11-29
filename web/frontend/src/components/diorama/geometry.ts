import * as THREE from 'three';
export function soilGeometry(){
  const shape=new THREE.Shape();const w=1.65,d=1.4,r=.08;
  shape.moveTo(-w+r,-d);shape.lineTo(w-r,-d);shape.quadraticCurveTo(w,-d,w,-d+r);shape.lineTo(w,d-r);shape.quadraticCurveTo(w,d,w-r,d);shape.lineTo(-w+r,d);shape.quadraticCurveTo(-w,d,-w,d-r);shape.lineTo(-w,-d+r);shape.quadraticCurveTo(-w,-d,-w+r,-d);
  const geometry=new THREE.ExtrudeGeometry(shape,{depth:.83,bevelEnabled:true,bevelSegments:1,steps:1,bevelSize:.04,bevelThickness:.04,curveSegments:2});
  geometry.rotateX(-Math.PI/2);geometry.translate(0,-.91,0);
  const colors:number[]=[];const pos=geometry.attributes.position;const color=new THREE.Color();
  for(let i=0;i<pos.count;i++){
    const y=pos.getY(i);const band=y>-.27?'#654126':y>-.49?'#805335':y>-.7?'#a16e43':'#74472b';
    color.set(band).multiplyScalar(.94+.08*Math.sin(pos.getX(i)*14+pos.getZ(i)*11));colors.push(color.r,color.g,color.b);
  }
  geometry.setAttribute('color',new THREE.Float32BufferAttribute(colors,3));
  // The deformable surface replaces the solid top cap, allowing a real seed depression.
  const result=new THREE.BufferGeometry();
  const kept:number[]=[];const normals=geometry.attributes.normal;
  for(let i=0;i<pos.count;i+=3)if(normals.getY(i)<.99)kept.push(i,i+1,i+2);
  for(const name of ['position','normal','color']){
    const source=geometry.getAttribute(name);const values:number[]=[];
    kept.forEach(i=>values.push(source.getX(i),source.getY(i),source.getZ(i)));
    result.setAttribute(name,new THREE.Float32BufferAttribute(values,3));
  }
  geometry.dispose();return result;
}
export function surfaceGeometry(){const g=new THREE.PlaneGeometry(3.28,2.78,24,20);g.rotateX(-Math.PI/2);return g;}
export function cropLeafGeometry(){
  const positions:number[]=[],indices:number[]=[],colors:number[]=[];const color=new THREE.Color();const rows=10,cols=6;
  for(let i=0;i<=rows;i++)for(let j=0;j<=cols;j++){
    const t=i/rows,s=j/cols*2-1;
    const width=Math.sin(Math.PI*t)**.8*.28*(1+.10*Math.cos(t*18));
    positions.push(s*width,t*.86,Math.sin(t*Math.PI)*.12-Math.abs(s)*.09+.14*t*t);
    color.set('#49792d').lerp(new THREE.Color('#91ab46'),Math.abs(s)*.32+t*.14);colors.push(color.r,color.g,color.b);
    if(i<rows&&j<cols){const a=i*(cols+1)+j,b=a+cols+1;indices.push(a,b,a+1,b,b+1,a+1);}
  }
  const g=new THREE.BufferGeometry();g.setIndex(indices);g.setAttribute('position',new THREE.Float32BufferAttribute(positions,3));g.setAttribute('color',new THREE.Float32BufferAttribute(colors,3));g.computeVertexNormals();return g;
}
export function rootGeometry(side:number){return new THREE.TubeGeometry(new THREE.CatmullRomCurve3([new THREE.Vector3(0,-.12,1.448),new THREE.Vector3(side*.2,-.3,1.448),new THREE.Vector3(side*.5,-.5,1.448),new THREE.Vector3(side*.8,-.74,1.448)]),10,.013,4,false);}
