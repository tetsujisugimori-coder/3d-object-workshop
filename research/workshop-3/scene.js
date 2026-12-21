import * as T from 'three';import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
const $=id=>document.getElementById(id), v=$('view'), error=$('error'), legend=$('legend');
const data=await fetch('household-data.json').then(r=>{if(!r.ok)throw Error('Data');return r.json()}).catch(e=>{error.textContent='台帳を読み込めません。HTTPで起動し直してください。';throw e});
let renderer;try{renderer=new T.WebGLRenderer({antialias:true});}catch(e){error.textContent='このブラウザーでは3Dの表示を開始できません。WebGL 2を確認してください。';throw e;}
renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));v.append(renderer.domElement);
const sc=new T.Scene();sc.background=new T.Color('#c8d5ca');sc.add(new T.HemisphereLight('#ffeed9','#74776e',2.8));const sun=new T.DirectionalLight('#fff3d2',2);sun.position.set(-4,7,4);sc.add(sun);
const cam=new T.PerspectiveCamera(40,1,.04,260), controls=new OrbitControls(cam,renderer.domElement);controls.maxDistance=170;controls.minDistance=.16;
const loader=new GLTFLoader(), cache=new Map();function model(f){if(!cache.has(f))cache.set(f,loader.loadAsync('assets/'+f).then(x=>x.scene).catch(e=>{cache.delete(f);throw e}));return cache.get(f).then(x=>x.clone(true));}
let force=true;const draw=()=>{force=true};controls.addEventListener('change',draw);renderer.setAnimationLoop(()=>{if(force){renderer.render(sc,cam);force=false;}});function resize(){renderer.setSize(v.clientWidth,v.clientHeight,false);cam.aspect=v.clientWidth/v.clientHeight;cam.updateProjectionMatrix();draw();}new ResizeObserver(resize).observe(v);
const floor=new T.Mesh(new T.PlaneGeometry(12,12),new T.MeshStandardMaterial({color:'#9ca583'}));floor.rotation.x=-Math.PI/2;floor.position.y=-.004;sc.add(floor);
let root=new T.Group();sc.add(root);let mode='kitchen', seq=0, target=new T.Vector3(0,.13,0), pose=new T.Vector3(1.8,1.28,2.08);
function home(){cam.position.copy(pose);controls.target.copy(target);controls.update();draw();}
home();$('home').onclick=home;
const pressed=id=>$(id).getAttribute('aria-pressed')==='true';
for(const [k,item] of Object.entries(data.objects))$('single').append(new Option(item.name,k));
for(const [k,item] of Object.entries({...data.sets,...data.placements})){
 const b=document.createElement('button');b.textContent=item.name;b.dataset.id=k;b.className=data.placements[k]?'tag':'';b.onclick=()=>{mode=k;$('single').value='';void rebuild(true);};$('sets').append(b);
}
function options(){for(const b of $('sets').children)b.setAttribute('aria-pressed',String(b.dataset.id===mode&&!$('single').value));}
function dims(f){const [a,b]=data.metrics[f].bounds_m;return a.map((v,i)=>Math.round((b[i]-v)*1000)).join(' × ')+' mm';}
function explodeParts(o){
 o.updateMatrixWorld(true);const org=new T.Box3().setFromObject(o).getCenter(new T.Vector3()),inv=o.matrixWorld.clone().invert(),a=[];o.traverse(q=>{if(q.isMesh)a.push(q);});
 for(const q of a){const c=new T.Box3().setFromObject(q).getCenter(new T.Vector3());const d=c.sub(org).multiplyScalar(.72);const par=q.parent;q.position.add(par.worldToLocal(d.clone().add(par.getWorldPosition(new T.Vector3()))));}
}
async function rebuild(reset=false){
 const serial=++seq,one=$('single').value, site=!one&&data.placements[mode], set=data.sets[mode], group=new T.Group();
 const exploded=pressed('explode')&&!site;
 const chosen=one?[[one,0,0,0]]:site?site.objects.map(p=>[p.asset,...p.xyz]):set.members.map(([n,x,z])=>[n,x,0,z]);
 const files=chosen.map(([n])=>data.objects[n][pressed('detail')?'light':'display']);
 options();$('explode').disabled=Boolean(site);error.textContent='';
 try{
  const o=await Promise.all(files.map(model));const terrain=site?await model(site.terrain):null;if(seq!==serial)return;
  if(terrain){terrain.position.fromArray(site.anchor.map(q=>-q));group.add(terrain);}
  for(let i=0;i<o.length;i++){
   const [name,x,y,z]=chosen[i], a=site?site.anchor:[0,0,0],m=o[i];
   m.position.set(x-a[0],y-a[1],z-a[2]);group.add(m);const q=site?.objects?.[i]?.support;if(q){const g=new T.Mesh(new T.BoxGeometry(q.width,q.height,q.depth),new T.MeshStandardMaterial({color:mode.endsWith("plinth")?"#77705e":"#997046"}));g.position.set(x-a[0]+q.x,y-a[1]+data.metrics[files[i]].bounds_m[0][1]-q.height/2,z-a[2]+q.z);group.add(g);}if(exploded)explodeParts(m);
  }
  sc.remove(root);root=group;sc.add(root);floor.visible=!site;
  target=new T.Vector3(0,.10,0);pose=one?new T.Vector3(.95,.82,1.13):site?new T.Vector3(2.4,1.65,2.65):new T.Vector3(2.1,1.39,2.3);
  if(reset)home();
  legend.textContent=site?site.limitations+' 移動前の配置基準と模式関係線の距離は約'+site.minDistanceToSchematicRouteM.toFixed(1)+'m。':(one?data.objects[one].name+' '+dims(files[0]):set.why)+(exploded?' 部品間隔を広げた拡大表示（組立順序ではない）。':'');
  window.atlasHouse={drawn:files,mode,site:site?.name??null,exploded,meshes:o.length,triangles:files.reduce((s,f)=>s+data.metrics[f].triangles,0)};draw();
 }catch(e){if(seq===serial){error.textContent='モデルを読み込めません。前の表示を維持します。選び直すと再試行できます。';window.atlasHouse={...window.atlasHouse,error:true};draw();}}
}
$('single').onchange=()=>void rebuild(true);
for(const id of ['detail','explode'])$(id).onclick=()=>{$(id).setAttribute('aria-pressed',String(!pressed(id)));void rebuild();};
await rebuild(true);
