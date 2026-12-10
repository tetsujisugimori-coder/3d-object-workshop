import * as T from 'three';
import {GLTFLoader} from '../art/vendor/examples/jsm/loaders/GLTFLoader.js';
import {OrbitControls} from '../art/vendor/examples/jsm/controls/OrbitControls.js';
import {fitOverview,visibleBounds} from '../art/overview.mjs';
const files={old:'../phase3/assets/HOBJ-001-light.glb',display:'ANT-crate-display.glb',light:'ANT-crate-light.glb',exact:'ANT-crate-exact.glb'};
const q=id=>document.getElementById(id),status=q('state'),stage=q('stage');
const scene=new T.Scene();scene.background=new T.Color(0x33473c);
const camera=new T.PerspectiveCamera(38,1,.01,50);
try{
 const r=new T.WebGLRenderer({antialias:true});r.setPixelRatio(Math.min(devicePixelRatio,1.5));stage.append(r.domElement);
 const ctl=new OrbitControls(camera,r.domElement);const l=new T.DirectionalLight(0xffe4b7,2.3);l.position.set(2,3,4);scene.add(l,new T.HemisphereLight(0xffeaca,0x495e4c,2.1));
 let model,token=0;
 function fit(){if(!model)return;const a=fitOverview(camera,visibleBounds(model));if(a){ctl.target.copy(a.center);ctl.update();r.render(scene,camera);}}
 function free(m){const textures=new Set();m?.traverse(o=>{if(!o.isMesh)return;o.geometry?.dispose();for(const a of [].concat(o.material??[])){for(const val of Object.values(a)){if(val?.isTexture)textures.add(val);}a.dispose();}});for(const t of textures)t.dispose();}
 const loader=new GLTFLoader();
 async function update(){
  const id=++token,key=q('variant').value;status.textContent='読み込み中…';
  try{
   const buffer=await fetch(files[key]).then(resp=>{if(!resp.ok)throw Error(resp.status);return resp.arrayBuffer();});
   const next=(await loader.parseAsync(buffer,'')).scene;
   if(id!==token){free(next);return;}
   if(model){scene.remove(model);free(model)}
   model=next;scene.add(model);fit();
   status.textContent=buffer.byteLength.toLocaleString()+' B · '+r.info.render.triangles.toLocaleString()+' 三角形 · '+r.info.render.calls+' 描画呼出';status.dataset.mode=key;
  }catch(e){if(id===token){status.textContent='読込失敗。確認ZIPを展開し、Windows通常ランチャーで再試行。';status.dataset.mode='error';}}
 }
 function size(){camera.aspect=stage.clientWidth/stage.clientHeight;camera.updateProjectionMatrix();r.setSize(stage.clientWidth,stage.clientHeight);fit();}
 ctl.addEventListener('change',()=>r.render(scene,camera));new ResizeObserver(size).observe(stage);
 q('variant').onchange=update;q('back').onclick=fit;
 size();await update();
}catch(e){status.textContent='WebGLを初期化できません。研究資料の比較表をご覧ください。';status.dataset.mode='error';}
