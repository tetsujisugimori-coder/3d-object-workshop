import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
const q=id=>document.getElementById(id);
const specs=[
 ['001','木箱',[.450,.250,.300],[-.38,0,-.25],'板組・蓋。基準寸法450×300×250mm。'],
 ['002','結桶',[.280,.220,.280],[.35,0,-.25],'側板・底板・箍。口径280mm。'],
 ['003','米俵',[.603,.380,.380],[-.38,0,.28],'藁と結束縄。横置き、長さ約600mm。'],
 ['004','竹籠',[.324,.245,.324],[.35,0,.28],'編み胴・口縁・底。口径約320mm。'],
];
const state=window.workshopAssembly={status:'loading',generation:0,draws:0,items:[],codes:[]}; const stage=q('stage');
let renderer,scene,camera,ctrl,group,token=0;
function view(){const d=q('model').value==='all'?1.8:1;camera.position.set(1.00*d,.68*d,.95*d); ctrl.target.set(0,.12,0); ctrl.update();}
function resize(){if(!renderer)return; const c=renderer.domElement;renderer.setSize(c.clientWidth,c.clientHeight,false);camera.aspect=c.clientWidth/c.clientHeight;camera.updateProjectionMatrix();}
function fail(code){state.status='error'; state.codes=[code];q('status').textContent='読込／確認に失敗：'+code;}
try {
 renderer=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});stage.append(renderer.domElement);
 scene=new T.Scene();scene.background=new T.Color(0x29312a);camera=new T.PerspectiveCamera(42,1,.02,20);ctrl=new OrbitControls(camera,renderer.domElement);ctrl.minDistance=.3;ctrl.maxDistance=5;
 scene.add(new T.HemisphereLight(0xffecd6,0x6f745d,2.2));const sun=new T.DirectionalLight(0xffe7cc,2);sun.position.set(2,3,1);scene.add(sun);
 scene.add(new T.GridHelper(3,30,0xb9a686,0x655f51));view();resize();new ResizeObserver(resize).observe(stage);
 renderer.setAnimationLoop(()=>{renderer.render(scene,camera);state.draws=renderer.info.render.calls;state.camera=camera.position.toArray();state.visible=state.items.map(({min,max})=>{const a=new T.Box3(new T.Vector3(...min),new T.Vector3(...max));return new T.Frustum().setFromProjectionMatrix(new T.Matrix4().multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse)).intersectsBox(a);});});
} catch {fail('WEBGL');}
const tolerance=.006;
async function load(){
 if(!renderer)return;
 const thisToken=++token, selected=q('model').value, lod=q('quality').value;
 state.status='loading';state.codes=[];state.items=[];state.generation=thisToken;q('status').textContent='読込中';
 if(group){ scene.remove(group);group.traverse(o=>{o.geometry?.dispose();for(const m of Array.isArray(o.material)?o.material:[o.material])m?.dispose();});group=null;}
 const entries=specs.filter(([id])=>selected==='all'||selected===id);
 try {
  const assetManifest=await fetch('../manifest.json',{signal:AbortSignal.timeout(8000)}).then(r=>{if(!r.ok)throw Error('MANIFEST');return r.json()});
  const data=await Promise.all(entries.map(async ([id,label,size,pos,note])=>{
   const name='HOBJ-'+id+'-'+lod+'.glb', url='../'+name;
   const r=await fetch(url,{signal:AbortSignal.timeout(8000)});if(!r.ok)throw Error('MISSING_ASSET:'+id);
   const bytes=await r.arrayBuffer(), expected=assetManifest[name];
   const sha256=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),b=>b.toString(16).padStart(2,'0')).join('');
   if(!expected||expected.bytes!==bytes.byteLength||expected.sha256!==sha256)throw Error('ASSET_IDENTITY:'+id);
   const {scene:obj}=await new GLTFLoader().parseAsync(bytes,'');
   const local=new T.Box3().setFromObject(obj,true), dim=local.getSize(new T.Vector3()), center=local.getCenter(new T.Vector3());
   if(local.isEmpty()||dim.toArray().some((n,i)=>!Number.isFinite(n)||Math.abs(n-size[i])>.022))throw Error('DIMENSION:'+id);
   if(Math.abs(center.x)>.012||Math.abs(center.z)>.012)throw Error('ORIGIN:'+id);
   obj.position.fromArray(selected==='all'?pos:[0,0,0]);
   const box=new T.Box3().setFromObject(obj,true), ground=box.min.y;
   if(ground>tolerance)throw Error('FLOATING:'+id);
   if(ground< -tolerance)throw Error('SUBMERGED:'+id);
   return {obj,box,meta:{id,label,lod,dim:dim.toArray(),min:box.min.toArray(),max:box.max.toArray(),ground,bytes:bytes.byteLength,sha256,note}};
  }));
  if(thisToken!==token)return;
  for(let i=0;i<data.length;i++)for(let j=0;j<i;j++){
   const a=data[i].box.clone().intersect(data[j].box);if(!a.isEmpty()&&a.getSize(new T.Vector3()).toArray().every(n=>n>.002))throw Error('ENVELOPE_OVERLAP');
  }
  group=new T.Group();for(const d of data)group.add(d.obj);scene.add(group);state.items=data.map(x=>x.meta);
  q('notes').replaceChildren(...state.items.flatMap(x=>{const dt=document.createElement('dt'),dd=document.createElement('dd');dt.textContent=x.label;dd.textContent=x.dim.map(d=>Math.round(d*1000)).join(' × ')+' mm（幅・高さ・奥行） / '+x.bytes.toLocaleString()+' B。'+x.note;return [dt,dd];}));state.status='ready';q('status').textContent=selected==='all'?'4品表示（同じ縮尺）':'個別表示';
 } catch(e){if(thisToken===token)fail(e.message);}
}
for(const id of ['model','quality'])q(id).onchange=()=>{view();load();};
q('home').onclick=view;q('orbit').onclick=()=>{const d=camera.position.clone().sub(ctrl.target).applyAxisAngle(new T.Vector3(0,1,0),.45);camera.position.copy(ctrl.target).add(d);ctrl.update();};
q('zoom').onclick=()=>{const d=camera.position.clone().sub(ctrl.target);if(d.length()>.38)camera.position.copy(ctrl.target).addScaledVector(d,.83);ctrl.update();};
load();
