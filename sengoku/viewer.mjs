import * as T from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
const stage=document.querySelector('#stage'),poster=document.querySelector('#poster'),status=document.querySelector('#status');
const uri=(file)=>globalThis.sengokuInline?.[file]??new URL('./media/'+file,import.meta.url).href;
for(const im of document.querySelectorAll('[data-photo]'))im.src=uri(im.dataset.photo+'.jpg');
const dirs={angle:[.37,.18,1],front:[0,0,1],rear:[0,0,-1],side:[1,0,0]};
const sc=new T.Scene();sc.background=new T.Color(0x313a36);
sc.add(new T.HemisphereLight(0xffecd1,0x889991,2.45));
for(const [c,i,x,y,z] of [[0xffe4c3,2.5,2,4,5],[0xcbdfff,2,-3,3,-5]]){
 const l=new T.DirectionalLight(c,i);l.position.set(x,y,z);sc.add(l);
}
let id='pair',view='angle',ready=false,r,c,o,explode=false;
const models=new Map();
const glyph=document.querySelector('#glyph'),wind=document.querySelector('#wind'),exp=document.querySelector('#explode');
const box=new T.Box3(),target=new T.Vector3();
function render(){if(ready)r.render(sc,c);}
function refresh(reset=false){
 const type=glyph.value;
 for(const [n,g] of models){
  const [key,style]=n.split(':');
  const mark=type==='comparison'?(key==='nobori'?'hojo':'toyotomi'):type;
  g.visible=(id==='pair'||id===key)&&style===mark;
  g.position.set(id==='pair'?(key==='nobori'?-0.58:.69):0,id==='pair'&&key==='sashimono'?.67:0,0);
  g.traverse(obj=>{
   if(!obj.isMesh||obj.userData.stand)return;
   if(!obj.userData.orig)obj.userData.orig=obj.position.clone();
   obj.position.copy(obj.userData.orig);
   if(explode)obj.position.x+=obj.name.includes('_tie_')?.25:/_cloth|_hem_|_mark_/.test(obj.name)?.49:0;
   if(obj.morphTargetInfluences)obj.morphTargetInfluences.fill(0);
   if(obj.morphTargetInfluences&&+wind.value)obj.morphTargetInfluences[+wind.value-1]=1;
  });
 }
 for(const b of document.querySelectorAll('[data-model]'))b.setAttribute('aria-pressed',String(b.dataset.model===id));
 for(const b of document.querySelectorAll('[data-view]'))b.setAttribute('aria-pressed',String(b.dataset.view===view));
 exp.setAttribute('aria-pressed',String(explode));
 if(!ready){poster.src=uri((explode?'exploded':view==='rear'?'rear':type==='none'?'plain':'crest')+'.jpg');return;}
 if(reset){
  box.makeEmpty(); for(const g of models.values())if(g.visible)box.union(new T.Box3().setFromObject(g));
  box.getCenter(target);const a=stage.clientWidth/stage.clientHeight,d=box.getSize(new T.Vector3()),h=Math.max(d.y*1.30,d.x*1.3/a,1);
  Object.assign(c,{left:-h*a/2,right:h*a/2,top:h/2,bottom:-h/2,zoom:1});c.updateProjectionMatrix();
  c.position.copy(target).add(new T.Vector3(...dirs[view]).normalize().multiplyScalar(7));o.target.copy(target);o.update();
 }
 render();status.textContent='3D参考模型を表示中。正面・背面・側面を切り替え、ドラッグで回転できます。';
 window.sengoku={state:'ready',id,view,glyph:type,wind:+wind.value,explode,camera:c.position.toArray(),calls:r.info.render.calls,assets:[...models].filter(([,g])=>g.visible).map(([n])=>n)};
}
for(const b of document.querySelectorAll('[data-model]'))b.onclick=()=>{id=b.dataset.model;refresh(true);};
for(const b of document.querySelectorAll('[data-view]'))b.onclick=()=>{view=b.dataset.view;refresh(true);};
glyph.onchange=()=>refresh();wind.onchange=()=>refresh();exp.onclick=()=>{explode=!explode;refresh(true);};refresh();
try {
 r=new T.WebGLRenderer({antialias:true});r.setPixelRatio(Math.min(2,window.devicePixelRatio||1));r.toneMapping=T.ACESFilmicToneMapping;
 c=new T.OrthographicCamera(-2,2,2,-2,.05,60);o=new OrbitControls(c,r.domElement);o.enablePan=false;o.minZoom=.7;o.maxZoom=5;o.addEventListener('change',render);
 const l=new GLTFLoader();
 const variants=['nobori','sashimono'].flatMap(id=>['none','hojo','toyotomi'].map(style=>({id,style})));
 await Promise.all(variants.map(async({id,style})=>{
  const g=(await l.loadAsync(uri(id+(style==='none'?'':'-'+style)+'.glb'))).scene,b=new T.Box3().setFromObject(g);
  const marks=g.children.filter(o=>o.name.includes('_mark_')).map(o=>o.name);
  if(g.children.length!==(style==='none'?22:23)||(style==='none'?marks.length!==0:marks.length!==1||marks[0]!==id+'_mark_'+style)||Math.abs(b.max.y-(id==='nobori'?2.81:1.16))>.0004||!g.children.some(o=>o.morphTargetInfluences?.length===2))throw new Error('模型契約不一致');
  // Clearly modern exhibit stand; absent in all GLB and Blender authoring masters.
  const stand=new T.Mesh(new T.CylinderGeometry(.14,.16,.045,32),new T.MeshStandardMaterial({color:0x4f5c59,roughness:.8}));
  stand.userData.stand=true;stand.position.y=id==='nobori'?.0225:-.3025;g.add(stand);
  models.set(id+':'+style,g);sc.add(g);
 }));
 r.domElement.setAttribute('aria-label','戦国の旗の参考3D模型');stage.append(r.domElement);
 ready=true;poster.hidden=true;const fit=()=>{r.setSize(stage.clientWidth,stage.clientHeight);refresh(true);};new ResizeObserver(fit).observe(stage);fit();
}catch(err){r?.dispose();status.textContent='3D非対応か模型を読み込めないため、実制作画像を表示しています。';window.sengoku={state:'fallback',error:String(err)};}
