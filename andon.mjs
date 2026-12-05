import * as T from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
const status=document.querySelector('#comparison-status');
const state={status:'loading', lit:false, open:false, views:[], camera:[],revision:'variants'};
window.andonStudy=state;
let spinning=false;
const eye=new T.Vector3(.57,.48,.78), target=new T.Vector3(0,.178,0);
const views=[];
function controlsChanged(origin){
  if(spinning)return;
  spinning=true;
  for(const v of views)if(v!==origin){v.camera.position.copy(origin.camera.position);v.camera.zoom=origin.camera.zoom;v.camera.updateProjectionMatrix();v.controls.target.copy(origin.controls.target);v.controls.update();}
  state.camera=origin.camera.position.toArray();
  spinning=false;
}
function makeView(id){
 const root=document.querySelector('#view-'+id), scene=new T.Scene();scene.background=new T.Color('#e7e3db');
 const camera=new T.OrthographicCamera(-.27,.27,.27,-.27,.01,10);camera.position.copy(eye);
 const renderer=new T.WebGLRenderer({antialias:true});renderer.setPixelRatio(Math.min(2,devicePixelRatio));renderer.outputColorSpace=T.SRGBColorSpace;
 root.append(renderer.domElement);
 const controls=new OrbitControls(camera,renderer.domElement);controls.target.copy(target);controls.enablePan=false;controls.minZoom=.7;controls.maxZoom=3;controls.update();
 scene.add(new T.HemisphereLight(0xfff7e9,0x8e8278,2.2));
 const key=new T.DirectionalLight(0xffead1,2.35);key.position.set(-.4,.8,.7);scene.add(key);
 const v={root,id,scene,renderer,camera,controls,paper:[],flame:[],front:[]};views.push(v);
 const resize=()=>{const w=root.clientWidth,h=root.clientHeight;if(!w||!h)return;const ratio=w/h;camera.left=-.27*ratio;camera.right=.27*ratio;camera.updateProjectionMatrix();renderer.setSize(w,h);};
 new ResizeObserver(resize).observe(root);resize();
 controls.addEventListener('change',()=>controlsChanged(v));
 return v;
}
function compareSize(min,max,mm){const z=max.clone().sub(min).toArray();const got=[z[0],z[2],z[1]].map(m=>1000*m);if(got.some((n,i)=>!Number.isFinite(n)||Math.abs(n-mm[i])>1))throw Error('寸法・単位が一致しません');return got;}
async function asset(v, d){
 if(!/^\.\/assets\/andon-[ab](-first)?\.glb$/.test(d.model)||!Array.isArray(d.front)||!d.front.length||!Array.isArray(d.partNames)||d.partNames.length!==d.parts)throw Error('比較台帳異常');
 const resp=await fetch(d.model);if(!resp.ok)throw Error('GLB取得不可');
 const bytes=await resp.arrayBuffer();if(bytes.byteLength!==d.bytes)throw Error('GLBの長さが一致しません');
 if(globalThis.crypto?.subtle){const digest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),b=>b.toString(16).padStart(2,'0')).join('');if(digest!==d.sha256)throw Error('GLBハッシュが一致しません');}
 const {scene,parser}=await new GLTFLoader().parseAsync(bytes,'');scene.updateMatrixWorld(true);
 const bounds=new T.Box3().setFromObject(scene), got=compareSize(bounds.min,bounds.max,d.bounds);
 const names=new Set(), byName=new Map();
 scene.traverse(node=>{
   const idx=parser.associations.get(node)?.nodes;
   const source=parser.json.nodes?.[idx];if(!source?.name)return;
   if(byName.has(source.name))throw Error('部品IDが重複しています');
   byName.set(source.name,node);
   if(source.mesh===undefined)return;
   names.add(source.name);
   const isPaper=/^Paper/i.test(source.name), isFlame=/^Flame/i.test(source.name);
   if(!isPaper&&!isFlame)return;
   const geometries=node.isMesh?[node]:node.children.filter(o=>o.isMesh&&parser.associations.get(o)?.nodes===undefined);
   for(const o of geometries){
    const mats=Array.isArray(o.material)?o.material:[o.material];
    if(isPaper){
     o.material=Array.isArray(o.material)?mats.map(m=>m.clone()):o.material.clone();
     for(const m of Array.isArray(o.material)?o.material:[o.material])if(m.emissive)v.paper.push([m,m.emissive.clone(),m.emissiveIntensity]);
    }
    if(isFlame){v.flame.push(o);o.visible=false;}
   }
 });
 if(names.size!==d.parts||new Set(d.partNames).size!==d.parts||!d.partNames.every(x=>names.has(x))||!v.paper.length)throw Error('部品台帳と一致しません');
 for(const name of d.front){const part=byName.get(name);if(!part)throw Error('前板がありません');v.front.push([part,part.position.clone()]);}
 return {scene, parts:names.size,bounds:got,paper:v.paper.length};
}
function setLight(lit){
 state.lit=lit;document.querySelector('#light').setAttribute('aria-pressed',lit);document.querySelector('#light').textContent=lit?'消灯':'点灯';
 for(const v of views){for(const [m,base,intensity] of v.paper){m.emissive.copy(lit?new T.Color('#e47821'):base);m.emissiveIntensity=lit?.67:intensity;}for(const o of v.flame)o.visible=lit;}
}
function setOpen(open){
 state.open=open;let b=document.querySelector('#interior');b.setAttribute('aria-pressed',open);b.textContent=open?'前板を戻す':'前板を上げる';
 for(const v of views)for(const [o,p] of v.front){o.position.copy(p);const world=o.getWorldPosition(new T.Vector3());world.y+=open?.045:0;o.position.copy(o.parent.worldToLocal(world));}
}
function camera(direction){for(const v of views){v.camera.position.copy(direction==='front'?new T.Vector3(0,.178,1):eye);v.camera.zoom=1;v.camera.updateProjectionMatrix();v.controls.update();}}
for(const [id, fn] of Object.entries({light:()=>setLight(!state.lit),interior:()=>setOpen(!state.open),front:()=>camera('front'),reset:()=>camera('reset'),in:()=>zoom(1.2),out:()=>zoom(1/1.2)}))document.getElementById(id).onclick=()=>{if(state.status==='ready')fn();};
function zoom(factor){for(const v of views){v.camera.zoom=T.MathUtils.clamp(v.camera.zoom*factor,.7,3);v.camera.updateProjectionMatrix();}}
function evaluation(rows){const box=document.querySelector('#comparison-evaluation');for(const row of rows){const div=document.createElement('div');div.className='eval-row';const label=document.createElement('strong');label.textContent=row.label;div.append(label,document.createTextNode(row.note));box.append(div);}}
try {
 const res=await fetch('./assets/andon-study.json');if(!res.ok)throw Error('比較台帳取得不可');const study=await res.json();
 if(study.workId!=='OBJ-002'||study.id!=='AI3D-004'||study.variants?.length!==2)throw Error('比較台帳異常');
 evaluation(study.evaluation);
 makeView('a');makeView('b');
 async function pick(revision){
  state.status='loading';status.textContent='模型を切り替え中';const picker=document.querySelector('#revision');picker.disabled=true;
  try{
   const incoming=await Promise.all(views.map((v,i)=>{const draft={...v,paper:[],flame:[],front:[]};return asset(draft,study[revision][i]).then(payload=>({draft,payload}));}));
   state.views=incoming.map(({draft,payload:{scene,...numbers}},i)=>{
    const v=views[i];if(v.model)v.scene.remove(v.model);v.model=scene;v.scene.add(scene);
    for(const k of ['paper','flame','front'])v[k]=draft[k];
    return numbers;
   });
   state.revision=revision;setOpen(false);setLight(state.lit);
   state.camera=views[0].camera.position.toArray();state.status='ready';status.textContent='2模型を表示中。回転・拡大は同期します。';
  }catch(e){state.error=String(e);state.status='error';status.textContent='比較模型を表示できません。資料と評価はこのページで読めます。';}
  finally {picker.disabled=false;document.querySelector('#interior').disabled=revision==='first'||state.status!=='ready';}
 }
 document.querySelector('#revision').onchange=e=>pick(e.target.value);
 await pick('variants');
 function frame(){for(const v of views)v.renderer.render(v.scene,v.camera);requestAnimationFrame(frame);}
 frame();
} catch(e){state.status='error';status.textContent='比較模型を表示できません。資料と評価はこのページで読めます。';state.error=String(e);}
