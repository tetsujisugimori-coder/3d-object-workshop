import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
import {resolve} from 'node:path';

const vendor=pathToFileURL(resolve(process.env.W5_THREE_MODULE||'vendor/build/three.module.js')).href;
const T=await import(vendor);
const source=readFileSync(new URL('./overview.mjs',import.meta.url),'utf8').replace("'three'",JSON.stringify(vendor));
const {visibleBounds,fitOverview}=await import('data:text/javascript;base64,'+Buffer.from(source).toString('base64'));
const v=(...xyz)=>new T.Vector3(...xyz);
const cube=(a,b,c)=>new T.Mesh(new T.BoxGeometry(a,b,c));
function check(camera,o,marginX=.06,marginY=.06){
 camera.updateMatrixWorld(true);o.updateWorldMatrix(true,true);
 const a=o.geometry.attributes.position;
 for(let i=0;i<a.count;i++){
   const q=v().fromBufferAttribute(a,i).applyMatrix4(o.matrixWorld).project(camera);
   assert.ok([q.x,q.y,q.z].every(Number.isFinite));
   assert.ok(Math.abs(q.x)<=1-2*marginX+1e-5);
   assert.ok(Math.abs(q.y)<=1-2*marginY+1e-5);
   assert.ok(Math.abs(q.z)<1);
 }
}
test('nested translation, rotation, nonuniform scale; helper is excluded',()=>{
 const scene=new T.Scene(), parent=new T.Group(), item=cube(9,2,1), unrelated=cube(1e6,1e6,1e6);
 scene.position.set(784,25,-950);
 parent.scale.set(3,.45,1.9);parent.rotation.set(.3,1.1,2.1);
 scene.add(parent,unrelated);parent.add(item);unrelated.userData.overviewExclude=true;
 for(const aspect of [.22,.51,1,2.2]){
  const bounds=visibleBounds(scene);
  assert.ok(bounds.getSize(v()).length()<30);
  const p=new T.PerspectiveCamera(41,1,.001,8);
  assert.ok(fitOverview(p,bounds,{aspect}));check(p,item);
  const o=new T.OrthographicCamera(-2,2,2,-2,.001,8);o.zoom=1.5;
  assert.ok(fitOverview(o,bounds,{aspect,marginX:.15,marginY:.20}));check(o,item,.15,.20);
 }
});
test('selection scope only; excluded or hidden ancestors and empty preserve camera',()=>{
 const scene=new T.Scene(), hidden=new T.Group(), a=cube(1,1,1), b=cube(200,100,90);
 scene.add(a,hidden);hidden.add(b);hidden.visible=false;
 assert.ok(visibleBounds(b).isEmpty());assert.ok(visibleBounds(scene).equals(visibleBounds(a)));
 hidden.visible=true;hidden.userData.overviewExclude=true;
 assert.ok(visibleBounds(b).isEmpty());assert.ok(visibleBounds(scene).equals(visibleBounds(a)));
 const cam=new T.PerspectiveCamera();
 const before=cam.position.clone();
 assert.equal(fitOverview(cam,visibleBounds([])),null);assert.ok(cam.position.equals(before));
 assert.equal(fitOverview(cam,visibleBounds(a),{aspect:0}),null);
});
test('point, tiny and huge bounded objects',()=>{
 for(const d of [0,1e-10,1,1e8]){
  const a=cube(d,d*.5,d*2),cam=new T.PerspectiveCamera(39,1);
  const fit=fitOverview(cam,visibleBounds(a),{aspect:.28});
  assert.ok(fit.distance>0);assert.ok(cam.near>0&&cam.far>cam.near);check(cam,a);
 }
});
test('instances use individual world transforms, not shared local box',()=>{
 const a=new T.InstancedMesh(new T.BoxGeometry(2,2,2),undefined,2);
 a.setMatrixAt(0,new T.Matrix4().makeTranslation(-3,0,0));
 a.setMatrixAt(1,new T.Matrix4().makeTranslation(6,0,0));
 a.position.x=10;
 const b=visibleBounds(a);assert.equal(b.min.x,6);assert.equal(b.max.x,17);
});
