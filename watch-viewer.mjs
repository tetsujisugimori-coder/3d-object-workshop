// Adapted from Waltham Riverside Watch-offline-gallery.zip viewer.mjs.
// GLB and parts index were not reauthored for this exhibition.
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {RoomEnvironment} from './room.mjs';
export function startWatchViewer({model,index,expectedParts}) {
const $=id=>document.getElementById(id);
const wrap=$('view'), mode=$('mode'), selector=$('part'), info=$('info'), run=$('run'), power=$('power');
const scene=new THREE.Scene();scene.background=new THREE.Color('#273139');
const camera=new THREE.PerspectiveCamera(32,1,.05,60);camera.up.set(0,0,-1);
const renderer=new THREE.WebGLRenderer({antialias:true,alpha:false});renderer.setPixelRatio(Math.min(devicePixelRatio,1.65));renderer.localClippingEnabled=true;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.14;wrap.append(renderer.domElement);
const pm=new THREE.PMREMGenerator(renderer);const room=new RoomEnvironment();scene.environment=pm.fromScene(room,.045).texture;room.dispose();pm.dispose();
const controls=new OrbitControls(camera,renderer.domElement);controls.enableDamping=false;controls.minDistance=1.25;controls.maxDistance=18;
const normal=new THREE.Vector3(1,0,0), Y=new THREE.Vector3(0,1,0), hingeAxis=new THREE.Vector3(0,0,-1);
const clipping=new THREE.Plane(normal,0);
const diag=window.watchStudy={status:'loading',draws:0,nodes:0,selected:'',mode:'closed',sample:(id)=>{const p=records.find(x=>x.record.id===id);return p?{visible:p.obj.visible,position:p.obj.position.toArray(),rotation:p.obj.quaternion.toArray(),role:p.record.role}:null}};
let dirty=true,lastDraw=0,wasSized=false;const wake=()=>{dirty=true;};
const records=[]; let nowMode='front',playing=false,highlight=false,glass=true, elapsed=0,ghostTime=0,selected='',prev=performance.now();
function frame(v, instant=false){
 const rear=['rear','movement','explode','single'].includes(v);
 camera.up.set(0,0,-1);
 controls.target.set(0,0,0);
 camera.position.set(v==='explode'?2.4:1.94,rear?-6.6:6.0,v==='explode'?-2.6:-1.42); // +Y is the dial surface.
 if(v==='single'&&selected){const p=records.find(x=>x.record.id===selected); if(p){const box=new THREE.Box3().setFromObject(p.obj); if(!box.isEmpty()){const offset=new THREE.Vector3();box.getCenter(controls.target);box.getSize(offset);camera.position.set(-.8,-1,1).normalize().multiplyScalar(Math.max(1.25,offset.length()*2)).add(controls.target);}}}
 if(v==='front'||v==='rear')camera.position.multiplyScalar(1.10);
 if(camera.aspect<1&&v!=='single')camera.position.multiplyScalar(1/camera.aspect);
 controls.update(); if(instant)renderer.render(scene,camera);
 diag.camera=camera.position.toArray();
}
function preset(name){
 if(diag.status!=='ready')return;
 if(name==='reset'){frame(nowMode);wake();return;}
 const dirs={front:[0,1,0],back:[0,-1,0],side:[1,0,0],top:[0,.0001,-1]};
 if(!dirs[name])return;
 camera.up.set(0,0,-1);
 controls.target.set(0,0,0);
 camera.position.fromArray(dirs[name]).multiplyScalar(5.7/Math.min(1,camera.aspect));
 controls.update();wake();
}
for(const button of document.querySelectorAll('[data-camera]'))button.addEventListener('click',()=>preset(button.dataset.camera));
for(const button of document.querySelectorAll('[data-zoom]'))button.addEventListener('click',()=>{
 const ray=camera.position.clone().sub(controls.target), wanted=ray.length()*(Number(button.dataset.zoom)>0?.83:1.2);
 ray.setLength(THREE.MathUtils.clamp(wanted,controls.minDistance,controls.maxDistance));
 camera.position.copy(controls.target).add(ray);controls.update();wake();
});

new ResizeObserver(()=>{const w=wrap.clientWidth,h=wrap.clientHeight;if(w&&h){const first=!wasSized;wasSized=true;renderer.setSize(w,h);camera.aspect=w/h;camera.updateProjectionMatrix();if(first&&diag.status==='ready')frame(nowMode);wake()}}).observe(wrap);
const pathIds=new Set();
let payload=null;
function materials(o){let a=[];o.traverse(x=>{if(x.isMesh){const base=Array.isArray(x.material)?x.material:[x.material];x.material=Array.isArray(x.material)?base.map(m=>m.clone()):base[0].clone();a.push(...(Array.isArray(x.material)?x.material:[x.material]))}});return a}
function axisRotation(p,radians,axis=Y){p.obj.quaternion.multiply(new THREE.Quaternion().setFromAxisAngle(axis,radians))}
function show(dt){
 const placementRear=['rear','movement'].includes(nowMode), front=['front','section'].includes(nowMode), explode=nowMode==='explode', single=nowMode==='single';
 records.forEach((p,i)=>{
   const rr=p.record, role=rr.role??'', id=rr.id.toLowerCase(), rate=+rr.rate||0,grp=rr.family;
   p.poseFront=front||explode?-1.73:0;p.poseRear=placementRear||explode?1.73:0;
   p.split=explode?1:0;
   p.obj.position.copy(p.position);p.obj.quaternion.copy(p.quaternion);
   p.obj.visible=(nowMode!=='movement'||grp==='movement')&&(!single||rr.id===selected)&&(role!=='glass'||glass||single);
   if(role==='lidFront')axisRotation(p,p.poseFront,hingeAxis);
   if(role==='lidRear')axisRotation(p,p.poseRear,hingeAxis);
   if(p.split>.001){
     const base=(grp==='movement'?-1:1);
     const baseDistance=rr.explode??(.12+(i%12)*.055);
     if(role!=='case')p.obj.position.y+=p.split*base*baseDistance;
     if(grp==='movement'){p.obj.position.x+=(p.obj.position.x*0.35)*p.split;p.obj.position.z+=(p.obj.position.z*.35)*p.split}
   }
   if(role==='handHour')axisRotation(p,-elapsed*Math.PI*2/43200);
   else if(role==='handMinute')axisRotation(p,-elapsed*Math.PI*2/3600);
   else if(role==='handSecond')axisRotation(p,-elapsed*Math.PI*2/60);
   else if(/balance|pallet|anchor/.test(role)||/^(balance|pallet|anchor)/.test(id))axisRotation(p,Math.sin(elapsed*2*Math.PI*2.5)*(id.includes('pallet')||role==='anchor'?.085:.38));
   else if(rate)axisRotation(p,elapsed*Math.PI*2*rate);
   p.mats.forEach(m=>{
    const see=nowMode==='section';if((m.clippingPlanes?.length>0)!==see){m.clippingPlanes=see?[clipping]:[];m.needsUpdate=true;}
    if(m.emissive){const sel=rr.id===selected;const track=highlight&&pathIds.has(rr.id);
      m.emissive.set(sel?0x5d99b8:track?0xca7131:0x000000);m.emissiveIntensity=sel?.56:track?.7+.25*Math.sin(ghostTime*3-p.order):0;}
   });
 });
}
function selection(value){wake();selected=value;diag.selected=value;selector.value=value;const rr=records.find(p=>p.record.id===value)?.record;info.textContent=rr?rr.label+'：'+(rr.purpose??(rr.family==='movement'?'輪列・脱進・支持を構成する部品。展示用諸元。':'外装または表示を構成する部品。')):'模型をドラッグして回転。ホイールまたはピンチで拡大。'}
mode.addEventListener('change',()=>{wake();nowMode=mode.value;diag.mode=nowMode;if(nowMode==='single'&&!selected)selection(records[0]?.record.id??'');show(0);frame(nowMode);});
selector.addEventListener('change',()=>{selection(selector.value);if(nowMode==='single'){show(0);frame(nowMode);}});
run.addEventListener('click',()=>{wake();playing=!playing;run.textContent=playing?'停止':'再生';diag.playing=playing;run.setAttribute('aria-pressed',String(playing));});
power.addEventListener('click',()=>{wake();highlight=!highlight;power.setAttribute('aria-pressed',String(highlight));diag.power=highlight;});
$('glass').addEventListener('click',()=>{glass=!glass;$('glass').setAttribute('aria-pressed',String(glass));wake();});
controls.addEventListener('change',wake);
let down=null;
renderer.domElement.addEventListener('webglcontextlost',event=>{event.preventDefault();diag.status='error';diag.reason='context-lost';wrap.hidden=true;$('poster').hidden=false;for(const id of ['mode','part','camera-controls','run','power','speed','glass'])$(id).disabled=true;$('load').textContent='3D表示を続けられません。参考画像をご覧ください。';renderer.setAnimationLoop(null);});
renderer.domElement.addEventListener('pointerdown',e=>down=[e.clientX,e.clientY]);
renderer.domElement.addEventListener('pointerup',e=>{
 if(!down||Math.hypot(e.clientX-down[0],e.clientY-down[1])>5)return;
 const r=renderer.domElement.getBoundingClientRect(),xy=new THREE.Vector2((e.clientX-r.left)/r.width*2-1,1-(e.clientY-r.top)/r.height*2);
 const ray=new THREE.Raycaster();ray.setFromCamera(xy,camera);
 const hits=ray.intersectObjects(records.filter(x=>x.obj.visible).map(x=>x.obj),true);
 for(const h of hits){let n=h.object;while(n&&!records.find(x=>x.obj===n))n=n.parent;if(n){const rr=records.find(x=>x.obj===n).record;if(rr.role==='glass')continue;selection(rr.id);break;}}
});
async function start(){
 try{
 const response=await fetch(index);if(!response.ok)throw new Error('部品台帳を取得できません');payload=await response.json();if(!Array.isArray(payload.parts)||payload.parts.length===0||(Number.isInteger(expectedParts)&&payload.parts.length!==expectedParts)||new Set(payload.parts.map(p=>p.id)).size!==payload.parts.length)throw new Error('部品台帳の形式が一致しません');const gltf=await new GLTFLoader().loadAsync(model);scene.add(gltf.scene);
 for(const rr of payload.parts){const obj=gltf.scene.getObjectByName(rr.id);if(!obj)throw new Error('部品の固定名が一致しません：'+rr.id);
 records.push({obj,record:rr,position:obj.position.clone(),quaternion:obj.quaternion.clone(),mats:materials(obj),poseFront:0,poseRear:0,split:0,order:records.length});
 selector.add(new Option(rr.label,rr.id));
 if(rr.rate||/power|spring|train|barrel|escape|balance|pallet|anchor/.test(rr.role??''))pathIds.add(rr.id);
 }
 show(0);frame(nowMode,true);diag.mode=nowMode;diag.nodes=records.length;diag.status='ready';
 $('poster').hidden=true;
 for(const id of ['mode','part','camera-controls','run','power','speed','glass'])$(id).disabled=false;
 $('load').textContent='外装・内部を選んで観察';
 renderer.setAnimationLoop(t=>{const dt=Math.max(0,Math.min(.12,(t-prev)/1000));prev=t;ghostTime+=dt;if(playing&&!document.hidden&&wrap.clientWidth&&wrap.clientHeight)elapsed+=dt*+$('speed').value;if(!wrap.clientWidth||!wrap.clientHeight)return;const moved=controls.update();diag.camera=camera.position.toArray();if((playing||dirty||moved)&&t-lastDraw>33){lastDraw=t;dirty=false;show(dt);renderer.render(scene,camera);diag.draws++;}diag.elapsed=elapsed;});
 }catch(e){diag.status='error';diag.reason=String(e.message);wrap.hidden=true;$('load').textContent='3D模型を読み込めません。参考画像をご覧ください。';}
}
return start();
}
