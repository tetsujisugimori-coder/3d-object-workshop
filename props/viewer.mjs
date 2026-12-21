import * as T from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
const data=window.propAssets;
const titles=['木箱','結桶','米俵','竹籠'], notes=['450×300×250 mm。板組、底板、外せる蓋。','口径280 mm・底径240 mm・高さ220 mm。底板、側板、箍2本。','長さ600 mm・径380 mm。藁の包みと結束縄。横置き。','口径320 mm・底径220 mm・高さ240 mm。開口、底・胴・縁を分離。'];
const q=x=>document.querySelector(x), state=window.props={index:0,quality:'display',status:'loading',view:'oblique'};
const pane=q('#pane'), img=q('#fallback'), label=q('#status');
let ctx, obj, seq=0;
function explode(){
 state.exploded=q('#exploded').checked;
 if(!obj || !ctx)return;
 obj.updateMatrixWorld(true);
 obj.traverse(x=>{
  if(!x.isMesh)return;
  x.userData.propsHome??=x.position.clone();
  x.position.copy(x.userData.propsHome);
 });
 if(!state.exploded)return;
 obj.updateMatrixWorld(true);
 obj.traverse(x=>{
  if(!x.isMesh)return;
  let b=new T.Box3().setFromObject(x), c=b.getCenter(new T.Vector3()), n=x.name;
  let delta = c.clone().sub(new T.Vector3(0,.12,0)).multiplyScalar(.34);
  if(n.includes('蓋')||n.includes('口縁'))delta.y+=.09;
  if(n.includes('底'))delta.y-=.032;
  if(n.includes('箍')||n.includes('縄'))delta.y+=.055;
  if(n.includes('藁の筋')||n.includes('端面'))delta.multiplyScalar(.53);
  const here=x.position.clone();
  x.position.copy(x.parent.worldToLocal(x.parent.localToWorld(here).add(delta)));
 });
}
function showStatus(value,message){state.status=value;label.textContent=message;img.hidden=value!=='fallback';if(ctx)ctx.r.domElement.hidden=value!=='ready';}
const pos={oblique:[1,-.45,1],front:[.01,.34,1],rear:[0,.34,-1],top:[0,1,.01],bottom:[0,-1,.01]};
function view(k){
 state.view=k;for(const b of document.querySelectorAll('[data-view]'))b.setAttribute('aria-pressed',String(b.dataset.view===k));
 if(!ctx)return;
 const [x,y,z]=pos[k];ctx.camera.position.set(x, y===-.45?.7:y,z).normalize().multiplyScalar(1.18);ctx.camera.position.y+=.12;ctx.ctrl.target.set(0,.12,0);ctx.ctrl.update();
}
try{
 const scene=new T.Scene(),camera=new T.PerspectiveCamera(36,1,.01,25),r=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
 r.setPixelRatio(Math.min(devicePixelRatio,1.5));r.outputColorSpace=T.SRGBColorSpace;scene.background=new T.Color(0x263630);
 const sun=new T.DirectionalLight(0xffe4c4,2);sun.position.set(2,4,3);scene.add(new T.HemisphereLight(0xfff1e3,0x807050,2),sun);
 const ctrl=new OrbitControls(camera,r.domElement);ctrl.enableDamping=true;pane.prepend(r.domElement);ctx={r,scene,ctrl,camera};
 new ResizeObserver(()=>{camera.aspect=pane.clientWidth/pane.clientHeight;camera.updateProjectionMatrix();r.setSize(pane.clientWidth,pane.clientHeight,false)}).observe(pane);
 r.setAnimationLoop(()=>{ctrl.update();r.render(scene,camera)});
}catch{}
async function load(i,quality){
 const epoch=++seq;state.index=i;state.quality=quality;
 q('#title').textContent=titles[i];q('#meta').textContent=notes[i];img.src=data.images[i];showStatus('loading','模型を読み込んでいます。');
 for(const b of document.querySelectorAll('[data-index]'))b.setAttribute('aria-pressed',String(+b.dataset.index===i));
 view(state.view);
 if(!ctx){showStatus('fallback','3D非対応のため、実モデルの撮影画像を表示しています。');return}
 try{
  const [base64,want,n]=data.models[i][quality], a=Uint8Array.from(atob(base64),s=>s.charCodeAt(0));
  if(a.length!==n||new TextDecoder().decode(a.subarray(0,4))!=='glTF')throw Error('GLB header');
  if(crypto.subtle){const got=[...new Uint8Array(await crypto.subtle.digest('SHA-256',a))].map(n=>n.toString(16).padStart(2,'0')).join('');if(got!==want)throw Error('digest')}
  const parsed=await new GLTFLoader().parseAsync(a.buffer,'');
  if(epoch!==seq)return;if(obj){ctx.scene.remove(obj);obj.traverse(x=>{x.geometry?.dispose();for(const m of [].concat(x.material||[]))m.dispose()})}
  obj=parsed.scene;ctx.scene.add(obj);
  let meshes=0;obj.traverse(x=>{if(x.isMesh)meshes++});if(!meshes)throw Error('empty');
  state.meshes=meshes;explode();showStatus('ready',quality==='display'?'細部版・回転操作ができます。':'景観向け軽量版・回転操作ができます。');
 }catch{if(epoch===seq)showStatus('fallback','3Dを読み込めません。実モデルの撮影画像を表示しています。')}
}
for(const b of document.querySelectorAll('[data-index]'))b.onclick=()=>load(+b.dataset.index,state.quality);
for(const b of document.querySelectorAll('[data-view]'))b.onclick=()=>view(b.dataset.view);
q('#exploded').onchange=explode;
q('#quality').onchange=e=>load(state.index,e.target.value);
void load(0,'display');
