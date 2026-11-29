import { useEffect, useMemo, useRef } from 'react';
import { Canvas, useFrame, useThree } from '@react-three/fiber';
import * as THREE from 'three';
import { clamp, dropAt, growthAt, seeded, smooth } from '../../lib/growthTimeline';
import { cropLeafGeometry, rootGeometry, soilGeometry, surfaceGeometry, seedGeometry, seedSeamGeometry, waterDropGeometry, soilHeight } from './geometry';
export interface DioramaState { progress:number; active:boolean; reduced:boolean; companion?:boolean; busy?:boolean; invalidate?:()=>void }
const up=new THREE.Vector3(0,1,0);
function Soil({state}:{state:DioramaState}){
  const surface=useRef<THREE.Mesh>(null);const topMaterial=useRef<THREE.MeshStandardMaterial>(null);const lastHole=useRef(Number.NaN);const rocks=useRef<THREE.InstancedMesh>(null);
  const geometry=useMemo(soilGeometry,[]);const top=useMemo(surfaceGeometry,[]);
  const soilColors=useMemo(()=>[new THREE.Color('#654329'),new THREE.Color('#443125')],[]);
  const roots=useMemo(()=>[-1,1].map(rootGeometry),[]);
  const pebbles=useMemo(()=>{const random=seeded(42);return Array.from({length:25},()=>(()=>{let x=(random()-.5)*3,z=(random()-.5)*2.4;if(x*x+z*z<.19)x+=x<0?-.5:.5;return {x,z,s:.023+random()*.035,r:random()*6};})());},[]);
  useEffect(()=>()=>{geometry.dispose();top.dispose();roots.forEach(g=>g.dispose());},[geometry,top,roots]);
  useEffect(()=>{if(!rocks.current)return;const dummy=new THREE.Object3D();pebbles.forEach((p,i)=>{dummy.position.set(p.x,.04,p.z);dummy.scale.setScalar(p.s);dummy.rotation.set(p.r,p.r*.7,0);dummy.updateMatrix();rocks.current!.setMatrixAt(i,dummy.matrix);rocks.current!.setColorAt(i,new THREE.Color(i%3===0?'#bd9870':i%3===1?'#83633d':'#9c794c'));});rocks.current.instanceMatrix.needsUpdate=true;if(rocks.current.instanceColor)rocks.current.instanceColor.needsUpdate=true;},[pebbles]);
  useFrame(()=>{
    const g=growthAt(state.progress);
    if(surface.current&&lastHole.current!==g.hole){const pos=top.attributes.position;for(let i=0;i<pos.count;i++)pos.setY(i,soilHeight(pos.getX(i),pos.getZ(i),g.hole));pos.needsUpdate=true;top.computeVertexNormals();lastHole.current=g.hole;}
    topMaterial.current?.color.lerpColors(soilColors[0],soilColors[1],smooth(.42,.61,state.progress)*.75);
  });
  return <group>
    <mesh geometry={geometry} castShadow receiveShadow><meshStandardMaterial vertexColors roughness={1}/></mesh>
    <mesh name="soil-surface" ref={surface} geometry={top} receiveShadow castShadow><meshStandardMaterial ref={topMaterial} color="#654329" roughness={1} side={THREE.DoubleSide}/></mesh>
    <instancedMesh ref={rocks} args={[undefined,undefined,pebbles.length]} castShadow frustumCulled={false}><icosahedronGeometry args={[1,0]}/><meshStandardMaterial roughness={1}/></instancedMesh>
    {roots.map((g,i)=><Root key={i} geometry={g} state={state}/>)}
    <mesh position={[-.78,-.48,1.44]} scale={[.18,.085,.025]}><dodecahedronGeometry args={[1,0]}/><meshStandardMaterial color="#c0a27c" roughness={1}/></mesh>
    <mesh position={[.98,-.7,1.44]} scale={[.12,.065,.025]}><dodecahedronGeometry args={[1,0]}/><meshStandardMaterial color="#bca17d" roughness={1}/></mesh>
  </group>;
}
function Root({geometry,state}:{geometry:THREE.BufferGeometry;state:DioramaState}){const mesh=useRef<THREE.Mesh>(null);useFrame(()=>{if(mesh.current)mesh.current.visible=state.progress>.48;});return <mesh ref={mesh} geometry={geometry}><meshStandardMaterial color="#c69b5d" roughness={1}/></mesh>;}
function Plant({state}:{state:DioramaState}){
  const plant=useRef<THREE.Group>(null);const stem=useRef<THREE.Mesh>(null);const seedLeaves=useRef<THREE.Group>(null);
  const branchGroups=useRef<(THREE.Group|null)[]>([]);const leafMeshes=useRef<(THREE.Mesh|null)[]>([]);const bolls=useRef<(THREE.Group|null)[]>([]);
  const leaf=useMemo(cropLeafGeometry,[]);
  const cylinder=useMemo(()=>{const g=new THREE.CylinderGeometry(1,1,1,7,1);g.translate(0,.5,0);return g;},[]);
  const branches=useMemo(()=>Array.from({length:8},(_,i)=>{const angle=i*2.399+.3;const length=.85-(i/8)*.22;const end=new THREE.Vector3(Math.cos(angle)*length,.4+(i%2)*.12,Math.sin(angle)*length);return {angle,end,base:.55+i*.245,quaternion:new THREE.Quaternion().setFromUnitVectors(up,end.clone().normalize())};}),[]);
  const leafRotations=useMemo(()=>branches.flatMap(b=>Array.from({length:3},(_,j)=>new THREE.Quaternion().setFromUnitVectors(up,new THREE.Vector3(Math.cos(b.angle+(j-1)*.9),.45,Math.sin(b.angle+(j-1)*.9)).normalize()))),[branches]);
  useEffect(()=>()=>{leaf.dispose();cylinder.dispose();},[leaf,cylinder]);
  useFrame(({clock})=>{
    const p=state.progress,g=growthAt(p),time=state.reduced?0:clock.elapsedTime;
    const height=g.sprout*(.55+g.stalk*2.4);
    if(plant.current){plant.current.visible=g.sprout>.001;plant.current.rotation.z=Math.sin(time*.85)*.015*g.canopy;plant.current.rotation.x=Math.sin(time*.63)*.009*g.canopy;}
    if(stem.current)stem.current.scale.set(.026+.045*g.stalk,height,.026+.045*g.stalk);
    if(seedLeaves.current){seedLeaves.current.position.y=.14+.28*g.sprout;seedLeaves.current.scale.setScalar(smooth(.46,.56,p)*(.72+.2*g.stalk));seedLeaves.current.rotation.y=g.sprout*.8;}
    branchGroups.current.forEach((branch,i)=>{if(!branch)return;const v=smooth(.59+i*.012,.72+i*.012,p);branch.position.y=branches[i].base*(.22+.78*g.stalk);branch.scale.setScalar(v);});
    leafMeshes.current.forEach((mesh,i)=>{if(!mesh)return;const unfurl=smooth(.62+Math.floor(i/3)*.012,.79+Math.floor(i/3)*.012,p);mesh.quaternion.copy(leafRotations[i]);mesh.rotateY((1-unfurl)*1.35);mesh.scale.set(.08+.92*unfurl,.85+.2*(i%3),.45+.55*unfurl);});
    bolls.current.forEach((boll,i)=>{if(!boll)return;const bloom=smooth(.81+i*.014,.9+i*.013,p);boll.scale.setScalar(bloom*.23);boll.rotation.y=time*.03;});
  });
  return <group name="cotton-crop" ref={plant} position={[0,.045,0]}>
    <mesh name="crop-stalk" ref={stem} geometry={cylinder} castShadow><meshStandardMaterial color="#577430" roughness={.8}/></mesh>
    <group name="seed-leaves" ref={seedLeaves}>
      {[-1,1].map((side,i)=><mesh key={side} geometry={leaf} rotation={[.2,side*.35,side*1.1]} castShadow><meshStandardMaterial vertexColors side={THREE.DoubleSide} roughness={.72} color={i?'#b8cb82':'#d2dca8'}/></mesh>)}
    </group>
    {branches.map((branch,i)=><group name={`branch-${i}`} key={i} ref={el=>{branchGroups.current[i]=el;}}>
      <mesh geometry={cylinder} quaternion={branch.quaternion.toArray()} scale={[.025,branch.end.length(),.025]} castShadow><meshStandardMaterial color="#688039" roughness={.9}/></mesh>
      {Array.from({length:3},(_,j)=><mesh key={j} ref={el=>{leafMeshes.current[i*3+j]=el;}} geometry={leaf} position={branch.end.clone().multiplyScalar(.42+j*.27).toArray()} quaternion={leafRotations[i*3+j].toArray()} castShadow receiveShadow><meshStandardMaterial vertexColors color={i%2?'#d0d5a1':'#a5c47d'} side={THREE.DoubleSide} roughness={.72}/></mesh>)}
      {i<6&&<group name={`cotton-boll-${i}`} ref={el=>{bolls.current[i]=el;}} position={branch.end.clone().add(new THREE.Vector3(0,.12,0)).toArray()}>
        {[-1,0,1].map((k,j)=><mesh key={j} position={[Math.sin(k*2.1)*.48,.25+Math.cos(k*2.1)*.15,Math.cos(k*2.1)*.35]} scale={[.75,.82,.72]} castShadow><sphereGeometry args={[1,10,6]}/><meshStandardMaterial color={j===1?'#fffae9':'#eee7d8'} roughness={.93}/></mesh>)}
        <mesh position={[0,-.4,0]} rotation={[Math.PI,0,0]}><coneGeometry args={[.65,.65,5]}/><meshStandardMaterial color="#958346" roughness={1}/></mesh>
      </group>}
    </group>)}
  </group>;
}
function FallingSeed({state}:{state:DioramaState}){
  const seed=useRef<THREE.Group>(null);const shell=useMemo(seedGeometry,[]),seam=useMemo(seedSeamGeometry,[]);
  useEffect(()=>()=>{shell.dispose();seam.dispose();},[shell,seam]);
  useFrame(()=>{
    if(!seed.current)return;
    const p=state.progress,g=growthAt(p),fall=clamp((p-.215)/.105),descent=fall*fall;
    seed.current.visible=p>=.2&&p<.39;
    seed.current.position.set(.3*(1-fall)**2,1.95-descent*2.18,.045*(1-fall));
    seed.current.scale.setScalar(g.seedAppear*g.seed);
    seed.current.rotation.set(.12+fall*.12,-.32+fall*.28,-.3+fall*.36);
  });
  return <group name="seed" ref={seed}>
    <mesh name="seed-shell" geometry={shell} castShadow><meshPhysicalMaterial vertexColors roughness={.57} clearcoat={.14} clearcoatRoughness={.6}/></mesh>
    <mesh geometry={seam}><meshStandardMaterial color="#3c2b1f" roughness={.9}/></mesh>
    <mesh position={[-.012,-.09,.111]} scale={[.023,.044,.006]} rotation={[0,0,.12]}><sphereGeometry args={[1,8,5]}/><meshStandardMaterial color="#cfad77" roughness={.88}/></mesh>
  </group>;
}
function Particles({state,compact}:{state:DioramaState;compact:boolean}){
  const dirt=useRef<THREE.InstancedMesh>(null);const water=useRef<THREE.InstancedMesh>(null);const splashes=useRef<THREE.InstancedMesh>(null);const nutrients=useRef<THREE.InstancedMesh>(null);const dust=useRef<THREE.Points>(null);
  const dummy=useMemo(()=>new THREE.Object3D(),[]);const waterGeometry=useMemo(waterDropGeometry,[]);
  useEffect(()=>()=>waterGeometry.dispose(),[waterGeometry]);
  const data=useMemo(()=>{const random=seeded(2545);return Array.from({length:48},()=>({angle:random()*Math.PI*2,speed:.3+random()*.7,offset:random(),height:.35+random()*.8}));},[]);
  const dustGeometry=useMemo(()=>{const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(new Float32Array((compact?24:48)*3),3));return g;},[compact]);
  useEffect(()=>()=>dustGeometry.dispose(),[dustGeometry]);
  useFrame(({clock})=>{
    const p=state.progress,g=growthAt(p),time=state.reduced?0:clock.elapsedTime;
    if(dirt.current){const t=(p-.318)/.075;for(let i=0;i<20;i++){const d=data[i],s=t>0&&t<1?Math.sin(t*Math.PI)*(.013+d.offset*.017):0;dummy.position.set(Math.cos(d.angle)*(.08+t*d.speed*.35),.035+Math.max(0,t*(.5+d.height*.25)-t*t*.9),Math.sin(d.angle)*(.08+t*d.speed*.35));dummy.rotation.set(t*6+d.angle,t*7,0);dummy.scale.setScalar(s);dummy.updateMatrix();dirt.current.setMatrixAt(i,dummy.matrix);}dirt.current.instanceMatrix.needsUpdate=true;}
    if(water.current&&splashes.current){for(let i=0;i<12;i++){const drop=dropAt(p,i),d=data[i+20],radius=.12+d.offset*.65,x=Math.cos(d.angle)*radius,z=Math.sin(d.angle)*radius;dummy.position.set(x,drop.y,z);dummy.rotation.set(0,0,0);dummy.scale.set(drop.fall?.057:0,drop.fall?.09:0,drop.fall?.057:0);dummy.updateMatrix();water.current.setMatrixAt(i,dummy.matrix);const s=drop.splash?drop.splashScale:0;dummy.position.set(x,.075,z);dummy.rotation.set(-Math.PI/2,0,0);dummy.scale.setScalar(s);dummy.updateMatrix();splashes.current.setMatrixAt(i,dummy.matrix);}water.current.instanceMatrix.needsUpdate=true;splashes.current.instanceMatrix.needsUpdate=true;}
    if(nutrients.current){for(let i=0;i<24;i++){const d=data[i],t=clamp((p-.6)/.24),angle=d.angle+t*Math.PI*5+(state.companion?time*(state.busy?.75:.25):0);dummy.position.set(Math.cos(angle)*(.72+d.offset*.7),.3+((d.offset+t*1.7+(state.companion?time*.07:0))%1)*2.7,Math.sin(angle)*(.72+d.offset*.7));dummy.rotation.set(0,0,0);dummy.scale.setScalar((state.companion?(state.busy?.8:.38):g.nutrients)*(.025+d.speed*.025));dummy.updateMatrix();nutrients.current.setMatrixAt(i,dummy.matrix);}nutrients.current.instanceMatrix.needsUpdate=true;}
    if(dust.current){const position=dustGeometry.attributes.position;for(let i=0;i<position.count;i++){const d=data[i];position.setXYZ(i,Math.cos(d.angle)*(.8+d.speed*1.9)+Math.sin(time*.2+i)*.07,.25+(d.offset*3+time*.055)%3.1,Math.sin(d.angle)*(.8+d.speed*1.9));}position.needsUpdate=true;}
  });
  return <>
    <instancedMesh name="dirt-burst" ref={dirt} args={[undefined,undefined,20]} frustumCulled={false} castShadow><icosahedronGeometry args={[1,0]}/><meshStandardMaterial color="#9d7046" roughness={1}/></instancedMesh>
    <instancedMesh name="water-droplets" ref={water} args={[waterGeometry,undefined,12]} frustumCulled={false}><meshPhysicalMaterial color="#a8d9df" roughness={.08} metalness={.02} clearcoat={1} clearcoatRoughness={.04} transparent opacity={.82} depthWrite={false}/></instancedMesh>
    <instancedMesh name="water-splashes" ref={splashes} args={[undefined,undefined,12]} frustumCulled={false}><torusGeometry args={[.22,.018,4,12]}/><meshStandardMaterial color="#aad9d4" emissive="#628d8a" emissiveIntensity={.3} roughness={.2}/></instancedMesh>
    <instancedMesh name="knowledge-particles" ref={nutrients} args={[undefined,undefined,24]} frustumCulled={false}><octahedronGeometry args={[1,0]}/><meshStandardMaterial color="#ffe19a" emissive="#ffc249" emissiveIntensity={2.1} roughness={.2}/></instancedMesh>
    <points ref={dust} geometry={dustGeometry} frustumCulled={false}><pointsMaterial size={compact?.023:.018} color="#d6ae61" transparent opacity={.5} depthWrite={false} sizeAttenuation/></points>
  </>;
}
export function World({state,compact}:{state:DioramaState;compact:boolean}){
  const {camera,invalidate}=useThree();const light=useRef<THREE.DirectionalLight>(null);const beams=useRef<THREE.Group>(null);
  useEffect(()=>{state.invalidate=invalidate;invalidate();return()=>{delete state.invalidate;};},[state,invalidate]);
  useFrame(({clock})=>{
    const g=growthAt(state.progress);
    const drift=state.companion&&!state.reduced?Math.sin(clock.elapsedTime*.18)*.09:0;
    const seedFocus=smooth(.16,.245,state.progress)*(1-smooth(.35,.5,state.progress));
    const angle=state.companion?1.22+drift:.58+smooth(.4,.98,state.progress)*.68;
    const radius=state.companion?10.05:(compact?8.6:8.2)-g.zoom*.3-seedFocus*1.85+g.harvest*.3;
    const targetY=.08+g.stalk*1.1+seedFocus*(1-g.seedDrop*.85)*.6;
    camera.position.set(Math.sin(angle)*radius,radius*(.64+.16*g.harvest),Math.cos(angle)*radius);camera.lookAt(0,targetY,0);
    if(light.current)light.current.intensity=3.2+g.nutrients*.8;
    if(beams.current){beams.current.visible=g.nutrients>.01;beams.current.scale.setScalar(.8+g.nutrients*.2);beams.current.children.forEach(child=>{((child as THREE.Mesh).material as THREE.MeshBasicMaterial).opacity=.008+g.nutrients*.018;});}
    if(state.active&&!state.reduced)invalidate();
    // All lifecycle values depend on p; time is reserved for ambient dust and mature sway.
  });
  return <>
    <ambientLight intensity={.38}/><hemisphereLight args={['#fff3df','#67543a',1.2]}/>
    <directionalLight ref={light} position={[-4,7,4]} color="#ffe8bb" intensity={3.2} castShadow shadow-mapSize-width={compact?(state.companion?256:512):1024} shadow-mapSize-height={compact?(state.companion?256:512):1024} shadow-camera-left={-5} shadow-camera-right={5} shadow-camera-top={6} shadow-camera-bottom={-4} shadow-normalBias={.035} shadow-bias={-.0001} shadow-radius={4}/>
    <directionalLight position={[4,3,-4]} color="#dce8e1" intensity={1.35}/>
    <group position={[0,.1,0]}><Soil state={state}/><Plant state={state}/><FallingSeed state={state}/><Particles state={state} compact={compact}/></group>
    <group ref={beams} position={[-.7,1.9,-.2]} rotation={[0,0,-.42]}>
      {[0,1,2].map(i=><mesh key={i} position={[i*.65,0,0]}><coneGeometry args={[.28,5,8,1,true]}/><meshBasicMaterial color="#ffcd65" transparent opacity={.035} depthWrite={false} side={THREE.DoubleSide} blending={THREE.AdditiveBlending}/></mesh>)}
    </group>
    <mesh rotation={[-Math.PI/2,0,0]} position={[0,-1.6,0]} receiveShadow><planeGeometry args={[200,200]}/><shadowMaterial transparent opacity={.15}/></mesh>
  </>;
}
function ContextGuard({onFailure}:{onFailure:()=>void}){
  const gl=useThree(s=>s.gl);
  useEffect(()=>{const canvas=gl.domElement;const lost=(event:Event)=>{event.preventDefault();onFailure();};canvas.addEventListener('webglcontextlost',lost);return()=>canvas.removeEventListener('webglcontextlost',lost);},[gl,onFailure]);
  return null;
}
export default function HarvestScene({state,compact,onFailure}:{state:DioramaState;compact:boolean;onFailure:()=>void}){
  return <Canvas camera={{position:[5,5,7],fov:38,near:.1,far:150}} shadows="soft" dpr={compact?1:[1,1.5]} frameloop="demand" gl={{antialias:!compact,alpha:true,powerPreference:'low-power'}} fallback={<p className="scene-unavailable">WebGL is not available. You can still open the assistant at /chat.</p>}><ContextGuard onFailure={onFailure}/><World state={state} compact={compact}/></Canvas>;
}
