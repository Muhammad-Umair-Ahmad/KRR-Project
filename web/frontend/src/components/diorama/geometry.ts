import * as THREE from 'three';
export function soilGeometry(){
  const shape=new THREE.Shape();const w=1.65,d=1.4,r=.08;
  shape.moveTo(-w+r,-d);shape.lineTo(w-r,-d);shape.quadraticCurveTo(w,-d,w,-d+r);shape.lineTo(w,d-r);shape.quadraticCurveTo(w,d,w-r,d);shape.lineTo(-w+r,d);shape.quadraticCurveTo(-w,d,-w,d-r);shape.lineTo(-w,-d+r);shape.quadraticCurveTo(-w,-d,-w+r,-d);
  const geometry=new THREE.ExtrudeGeometry(shape,{depth:.83,bevelEnabled:true,bevelSegments:2,steps:1,bevelSize:.055,bevelThickness:.045,curveSegments:4});
  geometry.rotateX(-Math.PI/2);geometry.translate(0,-.91,0);
  const colors:number[]=[];const pos=geometry.attributes.position;const color=new THREE.Color();
  for(let i=0;i<pos.count;i++){
    const y=pos.getY(i);const depth=Math.max(0,Math.min(1,(y+.95)/.95));
    color.set('#443024').lerp(new THREE.Color('#89603f'),depth*.72);
    const grain=Math.sin(y*27+pos.getX(i)*1.8+Math.sin(pos.getZ(i)*2.5))*.045+Math.sin(pos.getX(i)*19+pos.getZ(i)*23)*.025;
    color.multiplyScalar(1+grain);colors.push(color.r,color.g,color.b);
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
  const positions:number[]=[],indices:number[]=[],colors:number[]=[];const color=new THREE.Color();const rows=12,cols=8;
  for(let i=0;i<=rows;i++)for(let j=0;j<=cols;j++){
    const t=i/rows,s=j/cols*2-1;
    const width=Math.sin(Math.PI*t)**.78*.32*(1+.16*Math.cos(t*14));
    positions.push(s*width,t*.86,Math.sin(t*Math.PI)*.16-Math.abs(s)**1.4*.105+.17*t*t);
    color.set('#49792d').lerp(new THREE.Color('#91ab46'),Math.abs(s)*.32+t*.14);colors.push(color.r,color.g,color.b);
    if(i<rows&&j<cols){const a=i*(cols+1)+j,b=a+cols+1;indices.push(a,b,a+1,b,b+1,a+1);}
  }
  const g=new THREE.BufferGeometry();g.setIndex(indices);g.setAttribute('position',new THREE.Float32BufferAttribute(positions,3));g.setAttribute('color',new THREE.Float32BufferAttribute(colors,3));g.computeVertexNormals();return g;
}
export function rootGeometry(side:number){return new THREE.TubeGeometry(new THREE.CatmullRomCurve3([new THREE.Vector3(0,-.12,1.448),new THREE.Vector3(side*.2,-.3,1.448),new THREE.Vector3(side*.5,-.5,1.448),new THREE.Vector3(side*.8,-.74,1.448)]),10,.013,4,false);}

/** An asymmetric, pointed cotton-seed shell; no downloaded model or bitmap texture. */
export function seedGeometry(){
  const positions:number[]=[],colors:number[]=[],indices:number[]=[];const rows=16,sides=20,color=new THREE.Color();
  for(let i=0;i<=rows;i++)for(let j=0;j<=sides;j++){
    const t=i/rows,angle=j/sides*Math.PI*2;
    const radius=Math.sin(Math.PI*t)**.68*.157*(1-.17*t);
    const grain=1+.025*Math.sin(angle*7+t*19)+.012*Math.sin(angle*13-t*27);
    positions.push(Math.cos(angle)*radius*grain+.025*(t-.5), (t-.5)*.55, Math.sin(angle)*radius*.76*grain);
    const shade=.5+.5*Math.sin(angle*7+t*15)*Math.sin(t*31);
    color.set('#67432b').lerp(new THREE.Color('#b48a50'),.38+shade*.24);colors.push(color.r,color.g,color.b);
    if(i<rows&&j<sides){const a=i*(sides+1)+j,b=a+sides+1;indices.push(a,b,a+1,a+1,b,b+1);}
  }
  const g=new THREE.BufferGeometry();g.setIndex(indices);g.setAttribute('position',new THREE.Float32BufferAttribute(positions,3));g.setAttribute('color',new THREE.Float32BufferAttribute(colors,3));g.computeVertexNormals();return g;
}
export function seedSeamGeometry(){
  const points=Array.from({length:17},(_,i)=>{const t=.1+i/16*.8;return new THREE.Vector3(.025*(t-.5)+Math.sin(t*Math.PI)*.008,(t-.5)*.55,Math.sin(Math.PI*t)**.68*.157*(1-.17*t)*.76+.001);});
  return new THREE.TubeGeometry(new THREE.CatmullRomCurve3(points),20,.005,4,false);
}
export function waterDropGeometry(){
  const points=Array.from({length:9},(_,i)=>{const t=i/8;return new THREE.Vector2(Math.sin(Math.PI*t)**.68*(1-.55*t),t*2-1);});
  return new THREE.LatheGeometry(points,8);
}
export function soilHeight(x:number,z:number,hole:number){
  const terrain=.011*Math.sin(x*8.7+z*4.3)+.008*Math.sin(x*20.1-z*13.7)+.004*Math.cos(x*35.3+z*26.8);
  const r=x*x+z*z;
  return .025+terrain-hole*.24*Math.exp(-r*12)+hole*.05*Math.exp(-((Math.sqrt(r)-.31)**2)*65);
}
