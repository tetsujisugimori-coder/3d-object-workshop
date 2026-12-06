import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {cloth,clothDimensions} from './deform.mjs';

const el=id=>document.getElementById(id), host=el('stage'), poster=el('poster');
const input=globalThis.stageInline||{};
const url=input.asset||new URL('../sengoku/media/nobori-lite.glb',import.meta.url).href;
if(input.poster)poster.src=input.poster;
let renderer, camera, report, clothMesh, fixed, arrangement, pieces, scene;
const calm=new T.Color(0xd7bf96);
let type='cloth', playing=true, time=0, last=0, measuring=false;
const owned=new Set(), move=new T.Matrix4(), color=new T.Color();
const counts=[1,10,50,100,500], ways=['shared','unique','instance'];
const N=32,M=40, indices=[];
for(let j=0;j<M;j++)for(let i=0;i<N;i++){const a=j*(N+1)+i,b=a+N+1;indices.push(a,a+1,b,a+1,b+1,b);}
const now=()=>performance.now();
const timed=t=>Number(t.toFixed(2));
function draw(){renderer.render(scene,camera);}
function cameraFor(n=1){
 const focus=type==='cloth'?new T.Vector3(.35,1.45,0):new T.Vector3(0,1,0);
 const f=host.clientWidth/host.clientHeight, reverse=el('side').value==='rear';
 const d=(type==='cloth'?3.5:Math.max(3.8,Math.ceil(Math.sqrt(n))*2.52))/Math.min(1,f);
 Object.assign(camera,{left:-d*f/2,right:d*f/2,top:d/2,bottom:-d/2});
 camera.position.set((type==='cloth'?.4:-d*.39)*(reverse?-1:1),type==='cloth'?1.7:d*.53,(reverse?-1:1)*Math.max(7,d*.62));camera.lookAt(focus);
 camera.updateProjectionMatrix();
}
function updateCloth(t){
 const attr=clothMesh.geometry.attributes.position;
 const mode=el('mode').value;
 for(let j=0;j<=M;j++)for(let i=0;i<=N;i++)attr.setXYZ(j*(N+1)+i,...cloth(i/N,j/M,mode,t));
 attr.needsUpdate=true;
 clothMesh.geometry.computeVertexNormals(); clothMesh.geometry.computeBoundingSphere();
}
function tick(ms){
 if(last&&playing&&!measuring)time+=Math.min(.05,(ms-last)/1000);
 last=ms;
 if(!measuring&&type==='cloth'&&el('mode').value==='wind'&&playing){updateCloth(time);draw();}
 requestAnimationFrame(tick);
}
function setType(k){
 type=k; el('clothUI').hidden=k!=='cloth';el('rowsUI').hidden=k!=='rows';
 fixed.visible=k==='cloth';arrangement.visible=k==='rows';
 if(k==='cloth'){updateCloth(time);cameraFor();draw();}
 else{const n=+el('count').value, how=el('method').value; if(how==='unique'&&n>50)el('method').value='shared'; rebuild(n,el('method').value);}
}
function setup(){
 scene=new T.Scene();scene.background=new T.Color(0x48524c);
 scene.add(new T.HemisphereLight(0xffeed5,0x9faea5,2.45));
 const sun=new T.DirectionalLight(0xffe6cb,2.7);sun.position.set(3,6,4);scene.add(sun);
 renderer=new T.WebGLRenderer({antialias:false});
 renderer.setPixelRatio(Math.min(devicePixelRatio||1,1.5));
 camera=new T.OrthographicCamera(-2,2,2,-2,.05,2000);
 const resize=()=>{renderer.setSize(host.clientWidth,host.clientHeight);cameraFor(+el('count').value);draw();};
 new ResizeObserver(resize).observe(host);renderer.setSize(host.clientWidth,host.clientHeight);
 const g=new T.BufferGeometry();
 g.setIndex(indices);g.setAttribute('position',new T.Float32BufferAttribute(new Float32Array((N+1)*(M+1)*3),3));
 const mat=new T.MeshStandardMaterial({color:calm,roughness:.82,side:T.DoubleSide});
 clothMesh=new T.Mesh(g,mat);fixed=new T.Group();fixed.add(clothMesh);
 const stick=new T.Mesh(new T.CylinderGeometry(.022,.031,2.81,12),new T.MeshStandardMaterial({color:0x433218}));
 stick.position.y=2.81/2;fixed.add(stick);
 const head=new T.Mesh(new T.CylinderGeometry(.012,.014,.825,12),stick.material);head.rotation.z=Math.PI/2;head.position.set(.377,2.734,0);fixed.add(head);
 arrangement=new T.Group();scene.add(fixed,arrangement);
 updateCloth(0);cameraFor();host.append(renderer.domElement);poster.hidden=true;draw();requestAnimationFrame(tick);
}
function rebuild(n,how){
 if(!counts.includes(n)||!ways.includes(how)||how==='unique'&&n>50)throw new Error('配置の上限');
 updateStats('配置中');
 for(const g of owned)g.dispose();owned.clear();
 for(const child of arrangement.children)if(child.isInstancedMesh)child.dispose();
 arrangement.clear();
 const root=Math.ceil(Math.sqrt(n)), coord=i=>[(i%root-(root-1)/2)*1.9,0,(Math.floor(i/root)-(root-1)/2)*1.9];
 if(how==='instance'){
  for(const part of pieces){
   const inst=new T.InstancedMesh(part.geometry,part.material,n);arrangement.add(inst);
   for(let i=0;i<n;i++){
    const [x,y,z]=coord(i);move.makeTranslation(x,y,z).multiply(part.matrixWorld);inst.setMatrixAt(i,move);
    if(part.name.includes('_cloth'))inst.setColorAt(i,color.setHSL((i%5)*.08+.072,.18,.62));
   }
  }
 }else{
  for(let i=0;i<n;i++){
   const group=new T.Group();group.position.set(...coord(i));arrangement.add(group);
   for(const part of pieces){
    const geometry=how==='unique'?part.geometry.clone():part.geometry;
    if(how==='unique')owned.add(geometry);
    const mesh=new T.Mesh(geometry,part.material);mesh.matrixAutoUpdate=false;mesh.matrix.copy(part.matrixWorld);group.add(mesh);
   }
  }
 }
 cameraFor(n);draw();
 report={n,how,calls:renderer.info.render.calls,triangles:renderer.info.render.triangles,
  geometryCount:renderer.info.memory.geometries,JSHeapBytes:performance.memory?.usedJSHeapSize??null,
  GPUBytes:null,devicePixelRatio:renderer.getPixelRatio(),viewport:[innerWidth,innerHeight]};
 updateStats(JSON.stringify(report,null,2));return report;
}
function updateStats(v){el('stats').textContent=v;}
async function bench(n,how){
 if(!pieces||measuring)throw new Error('not ready');
 setType('rows');measuring=true;
 try{
  const start=now(),base=rebuild(n,how),setupMs=now()-start, frames=[], cpu=[];
  for(let i=0;i<8;i++){
   await new Promise(requestAnimationFrame);const t0=now();draw();const t1=now();
   if(i>0)cpu.push(timed(t1-t0));
   frames.push(t0);
  }
  const elapsed=frames.at(-1)-frames[0],results={...base,setupMs:timed(setupMs),rafMeanMs:timed(elapsed/7),
   rafApproxFps:timed(7000/elapsed),cpuSubmitMeanMs:timed(cpu.reduce((a,b)=>a+b,0)/cpu.length),intervals:7,flagGLBBytes:54672};
  updateStats(JSON.stringify(results,null,2));return results;
 }finally{measuring=false;}
}
window.flagStage={state:'loading',bench};
try{
 setup();
 const start=now(),data=await fetch(url);
 if(!data.ok)throw new Error('配置原本を取得できません');
 const bytes=await data.arrayBuffer();
 const sha=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),b=>b.toString(16).padStart(2,'0')).join('');
 if(bytes.byteLength!==54672||sha!=='02d79f8e1c9a4d7d111f25581e11070dea8734dd8d351572e38e7b84df879d17'||new DataView(bytes).getUint32(0,true)!==0x46546c67)throw new Error('配置原本の契約不一致');
 const object=(await new GLTFLoader().parseAsync(bytes,'')).scene;
 object.updateMatrixWorld(true);
 pieces=[];object.traverse(n=>{if(n.isMesh)pieces.push(n)});
 if(pieces.length!==22||pieces.some(n=>n.name.includes('_mark_')))throw new Error('配置原本の形状契約不一致');
 Object.assign(window.flagStage,{state:'ready',loadMs:timed(now()-start),clothSample:()=>Array.from(clothMesh.geometry.attributes.position.array.slice(-3)),clock:()=>time});
 el('status').textContent='無紋の参考幟。布形状比較・配置比較ができます。';
 el('cloth').onclick=()=>setType('cloth');el('rows').onclick=()=>setType('rows');el('mode').onchange=()=>{updateCloth(time);draw()};
 el('reset').onclick=()=>{time=0;playing=false;el('toggle').textContent='再生';updateCloth(time);draw();};
 el('toggle').onclick=()=>{playing=!playing;el('toggle').textContent=playing?'停止':'再生'};
 el('side').onchange=()=>{cameraFor(+el('count').value);draw()};
 el('apply').onclick=()=>{try{rebuild(+el('count').value,el('method').value)}catch(e){updateStats(e.message)}};
 el('measure').onclick=()=>{void bench(+el('count').value,el('method').value).catch(e=>updateStats(e.message))};
}catch(e){
 window.flagStage.state='fallback';el('status').textContent='3Dを利用できないため、無紋旗の画像を表示します。';renderer?.domElement?.remove();poster.hidden=false;
}
