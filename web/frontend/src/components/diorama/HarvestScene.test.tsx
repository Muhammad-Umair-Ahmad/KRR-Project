// @vitest-environment jsdom
import {describe,expect,it} from 'vitest';
import {create} from '@react-three/test-renderer';
import {useThree} from '@react-three/fiber';
import * as THREE from 'three';
import {World} from './HarvestScene';
import type {DioramaState} from './HarvestScene';
Object.assign(globalThis,{IS_REACT_ACT_ENVIRONMENT:true});
describe('real 3D scene lifecycle',()=>{
 it('grows and exactly reverses plant, seed, depression and camera transforms',async()=>{
  const state:DioramaState={progress:0,active:false,reduced:true};let camera:THREE.Camera|undefined;
  function CameraProbe(){camera=useThree(s=>s.camera);return null;}
  const renderer=await create(<><World state={state} compact={false}/><CameraProbe/></>);
  try{
   await renderer.advanceFrames(1,1/60);
   const plant=renderer.scene.findByProps({name:'cotton-crop'}).instance;
   const stem=renderer.scene.findByProps({name:'crop-stalk'}).instance;
   const seed=renderer.scene.findByProps({name:'seed'}).instance;
   const top=renderer.scene.findByProps({name:'soil-surface'}).instance as THREE.Mesh;
   const initialCamera=camera!.position.clone();
   const initialSurface=Array.from(top.geometry.attributes.position.array);
   expect(plant.visible).toBe(false);expect(seed.visible).toBe(false);
   state.progress=.33;await renderer.advanceFrames(1,1/60);
   expect(seed.visible).toBe(true);expect(seed.position.y).toBeLessThan(0);
   expect(Math.min(...Array.from(top.geometry.attributes.position.array).filter((_,i)=>i%3===1))).toBeLessThan(-.15);
   state.progress=1;await renderer.advanceFrames(1,1/60);
   expect(plant.visible).toBe(true);expect(stem.scale.y).toBeGreaterThan(2.8);expect(seed.visible).toBe(false);
   expect(camera!.position.y).toBeGreaterThan(initialCamera.y);
   const bloom=renderer.scene.findByProps({name:'cotton-boll-5'}).instance;
   expect(bloom.scale.x).toBeCloseTo(.23);
   state.progress=0;await renderer.advanceFrames(1,1/60);
   expect(plant.visible).toBe(false);expect(stem.scale.y).toBe(0);expect(bloom.scale.x).toBe(0);
   expect(camera!.position.toArray()).toEqual(initialCamera.toArray());
   expect(Array.from(top.geometry.attributes.position.array)).toEqual(initialSurface);
  }finally{await renderer.unmount();}
 });
 it('responds to chat activity without resetting the mature crop',async()=>{
  const state:DioramaState={progress:1,active:false,reduced:true,companion:true,busy:false};const renderer=await create(<World state={state} compact/>);
  try{
   await renderer.advanceFrames(1,1/60);const particles=renderer.scene.findByProps({name:'knowledge-particles'}).instance as THREE.InstancedMesh;
   const before=new THREE.Matrix4();particles.getMatrixAt(0,before);const idle=new THREE.Vector3().setFromMatrixScale(before).x;
   state.busy=true;await renderer.advanceFrames(1,1/60);const after=new THREE.Matrix4();particles.getMatrixAt(0,after);
   expect(new THREE.Vector3().setFromMatrixScale(after).x).toBeGreaterThan(idle);
   expect(renderer.scene.findByProps({name:'crop-stalk'}).instance.scale.y).toBeGreaterThan(2.8);
  }finally{await renderer.unmount();}
 });
 it('uses actual 3D meshes within the 15,000 triangle budget, including instances',async()=>{
  const state:DioramaState={progress:1,active:false,reduced:true};const renderer=await create(<World state={state} compact/>);
  try{
   await renderer.advanceFrames(1,1/60);let triangles=0,meshes=0;
   renderer.scene.instance.traverse(object=>{
    const mesh=object as THREE.Mesh;if(!mesh.isMesh)return;meshes++;
    const geometry=mesh.geometry;const count=(mesh as THREE.InstancedMesh).isInstancedMesh?(mesh as THREE.InstancedMesh).count:1;
    triangles+=(geometry.index?.count||geometry.attributes.position.count)/3*count;
    expect(Array.from(geometry.attributes.position.array).every(Number.isFinite)).toBe(true);
   });
   console.info(`3D scene budget: ${triangles} triangles across ${meshes} mesh objects, including all particle instances.`);
   expect(meshes).toBeGreaterThan(50);expect(triangles).toBeGreaterThan(5000);expect(triangles).toBeLessThan(15000);
  }finally{await renderer.unmount();}
 });
});
