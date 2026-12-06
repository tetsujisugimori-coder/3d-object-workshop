import * as T from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';

const stage=document.querySelector('#stage'),poster=document.querySelector('#poster'),status=document.querySelector('#status');
const states={sun:'日像旗',moon:'月像旗',pair:'日像旗と月像旗'};
const views={front:[0,0,1],rear:[0,0,-1],angle:[.52,.2,1],side:[1,0,0]};
let id='pair',view='angle',ready=false;
window.nishikiStudy={phase:'loading'};
const groups=new Map(), renderScene=new T.Scene();
renderScene.background=new T.Color(0x292733);
const sky=new T.HemisphereLight(0xffebd1,0xa6a2c0,2.1); renderScene.add(sky);
for(const [rgb,e,x,y,z] of [[0xffead0,3,2,6,4],[0xb6caff,2,-4,2,-3],[0xffffff,1,-3,3,4]]){
 const l=new T.DirectionalLight(rgb,e);l.position.set(x,y,z);renderScene.add(l);
}
let renderer,cc,camera;
const target=new T.Vector3();
function draw(){if(ready){renderer.render(renderScene,camera);}}
function select(){
 for(const [key,o] of groups){o.visible=id==='pair'||id===key;o.position.x=(id==='pair'&&key==='moon')?1.30:0;}
 for(const b of document.querySelectorAll('[data-model]'))b.setAttribute('aria-pressed',String(b.dataset.model===id));
 for(const b of document.querySelectorAll('[data-view]'))b.setAttribute('aria-pressed',String(b.dataset.view===view));
 poster.src=(globalThis.nishikiInline??{})[id+'.jpg']??new URL('./media/'+id+'.jpg',import.meta.url).href;
 if(ready){
 const aspect=stage.clientWidth/stage.clientHeight;
 const h=Math.max(3.48,(id==='pair'?2.75:1.35)/aspect);
 Object.assign(camera,{left:-h*aspect/2,right:h*aspect/2,top:h/2,bottom:-h/2,zoom:1});
 camera.updateProjectionMatrix();
 target.set(id==='pair'?.98:.33,1.55,0);
 camera.position.copy(target).add(new T.Vector3(...views[view]).normalize().multiplyScalar(7));
 cc.target.copy(target);cc.update();
 draw();
 status.textContent=states[id]+'の3D模型を表示中。';
 window.nishikiStudy={phase:'ready',id,view,camera:camera.position.toArray(),target:target.toArray(),renderCalls:renderer.info.render.calls,meshes:[...groups].map(([k,g])=>[k,g.children.length])};
 }
}
for(const b of document.querySelectorAll('[data-model]'))b.onclick=()=>{id=b.dataset.model;select();};
for(const b of document.querySelectorAll('[data-view]'))b.onclick=()=>{view=b.dataset.view;select();};
try {
 renderer=new T.WebGLRenderer({antialias:true,alpha:false});
 renderer.setPixelRatio(Math.min(2,devicePixelRatio||1));
 renderer.toneMapping=T.ACESFilmicToneMapping;renderer.toneMappingExposure=.88;
 camera=new T.OrthographicCamera(-2,2,2,-2,.05,50);
 cc=new OrbitControls(camera,renderer.domElement);cc.enablePan=false;cc.minZoom=.65;cc.maxZoom=4;cc.addEventListener('change',draw);
 const loader=new GLTFLoader();
 await Promise.all(['sun','moon'].map(async key=>{
  const url=(globalThis.nishikiInline??{})[key+'.glb']??new URL('./media/'+key+'.glb',import.meta.url).href;
  const model=(await loader.loadAsync(url)).scene;
  const bound=new T.Box3().setFromObject(model);
  if(model.children.length!==15 || Math.abs(bound.min.y)>0.0002 || Math.abs(bound.max.y-3.1085)>0.001)throw Error('模型の部品・座標を確認できません');
  groups.set(key,model);renderScene.add(model);
 }));
 const resize=()=>{renderer.setSize(stage.clientWidth,stage.clientHeight);select();};
 renderer.domElement.setAttribute('aria-label','回転できる錦の御旗の模型');renderer.domElement.setAttribute('role','img');
 stage.append(renderer.domElement);ready=true;poster.hidden=true;document.querySelector('#view-controls').disabled=false;
 new ResizeObserver(resize).observe(stage);resize();
} catch(err) {
 renderer?.dispose(); status.textContent='3Dを表示できないため、実制作画像に切り替えています。';
 window.nishikiStudy={phase:'fallback',diagnostic:String(err)};
}
