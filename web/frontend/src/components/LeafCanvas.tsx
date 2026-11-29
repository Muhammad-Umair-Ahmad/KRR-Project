import { useEffect, useMemo, useRef } from 'react';
import { Canvas, useFrame, useThree } from '@react-three/fiber';
import * as THREE from 'three';
import { makeLeafGeometry, makeMidribGeometry, makeVeinGeometry } from '../lib/leafGeometry';
export interface LeafAnimation { growth: number; glow: number; turn: number; scale: number; invalidate?: ()=>void }
function BotanicalModel({ animation }: {animation: LeafAnimation}) {
  const group=useRef<THREE.Group>(null);const blade=useRef<THREE.Mesh>(null);const veins=useRef<THREE.Group>(null);
  const geometry=useMemo(makeLeafGeometry,[]);
  const veinGeometries=useMemo(()=>[makeMidribGeometry(),...Array.from({length:9},(_,i)=>[makeVeinGeometry(.12+i*.079,-1),makeVeinGeometry(.12+i*.079,1)]).flat()],[]);
  const material=useMemo(()=>new THREE.MeshStandardMaterial({color:'#d5d67c',emissive:'#d9a83d',emissiveIntensity:.05,roughness:.63,metalness:.1}),[]);
  const { invalidate }=useThree();
  useEffect(()=>{animation.invalidate=invalidate;invalidate();return()=>{delete animation.invalidate;};},[animation,invalidate]);
  useEffect(()=>()=>{geometry.dispose();veinGeometries.forEach(g=>g.dispose());material.dispose();},[geometry,veinGeometries,material]);
  useFrame(()=>{
    if(!group.current||!blade.current||!veins.current)return;
    group.current.rotation.set(-.12,animation.turn,-.36);
    group.current.scale.setScalar(animation.scale);
    if(blade.current.morphTargetInfluences)blade.current.morphTargetInfluences[0]=animation.growth;
    veins.current.children.forEach(child=>{const mesh=child as THREE.Mesh;if(mesh.morphTargetInfluences)mesh.morphTargetInfluences[0]=animation.growth;});
    material.emissiveIntensity=.07+animation.glow*1.65;
  });
  return <group ref={group} position={[0,.12,0]}>
    <mesh ref={blade} geometry={geometry} castShadow receiveShadow frustumCulled={false}>
      <meshStandardMaterial vertexColors side={THREE.DoubleSide} roughness={.78} metalness={.03}/>
    </mesh>
    <group ref={veins}>{veinGeometries.map((g,i)=><mesh key={i} geometry={g} material={material} frustumCulled={false}/>)}</group>
    <mesh position={[.015,-2.25,.03]} rotation={[0,0,-.08]} castShadow><cylinderGeometry args={[.026,.05,.55,7]}/><meshStandardMaterial color="#7d843b" roughness={.9}/></mesh>
  </group>;
}
export default function LeafCanvas({animation,compact=false,onFailure}: {animation: LeafAnimation;compact?: boolean;onFailure?:()=>void}) {
  return <Canvas camera={{position:[0,.45,7.8],fov:42}} dpr={compact?1:[1,1.5]} frameloop="demand" shadows gl={{antialias:!compact,alpha:true,powerPreference:'low-power'}}
    fallback={null} onCreated={({gl})=>{gl.domElement.addEventListener('webglcontextlost',event=>{event.preventDefault();onFailure?.();},{once:true});}}>
    <ambientLight intensity={.9}/><hemisphereLight args={['#fff4d2','#6b5735',1.8]}/>
    <directionalLight position={[-3,5,4]} color="#ffda8b" intensity={3.5} castShadow shadow-mapSize-width={compact?256:512} shadow-mapSize-height={compact?256:512} shadow-normalBias={.03}/>
    <directionalLight position={[3,-1,-2]} color="#c8d9a3" intensity={1.1}/>
    <BotanicalModel animation={animation}/>
    <mesh rotation={[-Math.PI/2,0,0]} position={[0,-2.3,0]} receiveShadow><planeGeometry args={[12,12]}/><shadowMaterial opacity={.12}/></mesh>
    {/* A soft, local occlusion patch at the stalk, without an SSAO postprocessing pass. */}
    <mesh position={[.45,-1.92,-.28]} rotation={[-1.4,0,0]}><circleGeometry args={[.65,28]}/><meshBasicMaterial color="#51442d" transparent opacity={.055} depthWrite={false}/></mesh>
  </Canvas>;
}
