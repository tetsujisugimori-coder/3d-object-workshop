import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
const $=id=>document.getElementById(id), host=$('view'), now=()=>performance.now();
const round=v=>Math.round(v*100)/100;
const nativeCounts=[10,100,500,1000,3000];
let renderer, root, scene, camera, originals, checked, loadStats, busy=false, shown;
const tris=g=>(g.index?.count??g.attributes.position.count)/3;
const originalModelPromise=(async()=>{
  const loadBegin=now();
  const bytes=await (await fetch('./asset.glb')).arrayBuffer();
  const sha=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),v=>v.toString(16).padStart(2,'0')).join('');
  if(bytes.byteLength!==54672||sha!=='02d79f8e1c9a4d7d111f25581e11070dea8734dd8d351572e38e7b84df879d17')throw Error('固定GLBハッシュ不一致');
  const object=(await new GLTFLoader().parseAsync(bytes,'')).scene;object.updateMatrixWorld(true);
  const pieces=[];object.traverse(n=>{if(n.isMesh)pieces.push(n);});
  if(pieces.length!==22||pieces.map(x=>tris(x.geometry)).reduce((x,y)=>x+y,0)!==2180)throw Error('固定モデルの幾何条件不一致');
  loadStats={assetBytes:bytes.byteLength,sha,fetchParseMs:round(now()-loadBegin)};
  return pieces;
})();
const cloth=new T.MeshBasicMaterial({color:0xd3bd93,side:T.DoubleSide});
const pole=new T.MeshBasicMaterial({color:0x523a21});
const proxyCloth=new T.PlaneGeometry(.78,1.1);
const proxyPole=new T.BoxGeometry(.028,2.82,.026);
const reduced=[{geometry:proxyCloth,material:cloth,matrixWorld:new T.Matrix4().makeTranslation(.414,2.12,0),name:'proxy-cloth'},
 {geometry:proxyPole,material:pole,matrixWorld:new T.Matrix4().makeTranslation(0,1.41,0),name:'proxy-pole'}];
function make(n,mode,culling=true,shorten=false, fault='', yaw=0) {
 root.traverse(x=>{if(x.isInstancedMesh)x.dispose();});root.clear(); checked=[];
 const m=new T.Matrix4(), groups=new Map();
 const w=Math.ceil(Math.sqrt(n)), zcount=Math.ceil(n/w);
 const positions=Array.from({length:n},(_,i)=>new T.Vector3((i%w-(w-1)/2)*1.9,0,(Math.floor(i/w)-(zcount-1)/2)*1.9));
 if(fault==='move-out')positions[0].x+=w*25;
 const track=(mesh,part)=>{
   if(fault==='hide-mesh'&&checked.length===0)mesh.visible=false;
   const row={name:part.name,tri:tris(part.geometry),instances:mesh.isInstancedMesh?mesh.count:1,submissions:0};
   checked.push(row);mesh.frustumCulled=culling;mesh.onAfterRender=()=>row.submissions++;root.add(mesh);
 };
 for(const [i,pos] of positions.entries()){
  let list=originals;
  if(mode==='billboard'||mode==='lod'&&pos.distanceTo(new T.Vector3(0,0,(zcount-1)*1.9/2))>15)list=reduced;
  if(mode==='basis'){
    for(const part of list){const mesh=new T.Mesh(part.geometry,part.material);mesh.matrixAutoUpdate=false;
      mesh.matrix.makeTranslation(pos.x,pos.y,pos.z).multiply(part.matrixWorld);track(mesh,part);}
  } else {
    for(const part of list){
      const arr=groups.get(part)??[];
      if(mode==='billboard'&&part===reduced[0]) {
       m.makeRotationY(yaw); m.setPosition(pos); m.multiply(part.matrixWorld);
      }else m.makeTranslation(pos.x,pos.y,pos.z).multiply(part.matrixWorld);
      arr.push(m.clone());groups.set(part,arr);
    }
  }
 }
 for(const [part,mats] of groups){const mesh=new T.InstancedMesh(part.geometry,part.material,mats.length);
   for(let i=0;i<mats.length;i++)mesh.setMatrixAt(i,mats[i]);
   mesh.computeBoundingSphere();track(mesh,part);
 }
 resize(n,shorten,yaw);
 shown={n,mode,culling,shorten,fault,yaw};
}
function resize(n=500,shorten=false,yaw=0){
 const ar=host.clientWidth/host.clientHeight,s=Math.ceil(Math.sqrt(n))*2.55,d=s/Math.min(1,ar)*(shorten?.58:1);
 Object.assign(camera,{left:-d*ar/2,right:d*ar/2,top:d/2,bottom:-d/2});
 camera.position.set(Math.sin(yaw)*d*.8,d*.6,Math.cos(yaw)*d*.8);camera.lookAt(0,1.25,0);camera.updateProjectionMatrix();
 renderer.setSize(host.clientWidth,host.clientHeight,false);
}
function draw(){
 for(const q of checked)q.submissions=0;
 renderer.render(scene,camera);
 const audit=checked.reduce((a,x)=>({calls:a.calls+x.submissions,triangles:a.triangles+x.tri*x.instances*x.submissions}),{calls:0,triangles:0});
 const r=renderer.info.render, authored=checked.reduce((a,x)=>a+x.tri*x.instances,0);
 if(r.calls!==audit.calls||r.triangles!==audit.triangles)throw Error('描画計数と独立コールバックが不一致 '+JSON.stringify({r,audit}));
 return {calls:r.calls,triangles:r.triangles,geometryCount:renderer.info.memory.geometries,
   authoredTriangles:authored,notSubmittedTriangles:authored-r.triangles, independentPass:audit.calls===r.calls&&audit.triangles===r.triangles};
}
async function bench(n,mode,culling=true,shorten=false,fault='',yaw=0){
 if(busy||!nativeCounts.includes(n)||!['basis','instance','lod','billboard'].includes(mode))throw Error('invalid options');
 busy=true;$('run').disabled=true;
 try{
  const setup=now();make(n,mode,culling,shorten,fault,yaw);const q=draw(),setupMs=round(now()-setup);
  const t=[],submit=[];
  for(let i=0;i<9;i++){
    await new Promise(requestAnimationFrame);
    const s=now();draw();const delta=now()-s;
    if(i>0){t.push(s);submit.push(delta);}
  }
  const gaps=t.slice(1).map((v,i)=>v-t[i]),mean=gaps.reduce((a,b)=>a+b,0)/gaps.length;
  const percent=p=>round(gaps.toSorted((a,b)=>a-b)[Math.floor((gaps.length-1)*p)]);
  const measure={...shown,...q,...loadStats,setupMs,width:innerWidth,devicePixelRatio:renderer.getPixelRatio(),
    meanFrameMs:round(mean),medianFrameMs:percent(.5),p90FrameMs:percent(.9),rafApproxFps:round(1000/mean),
    frameStdevMs:round(Math.sqrt(gaps.reduce((s,v)=>s+(v-mean)**2,0)/gaps.length)),cpuSubmitMeanMs:round(submit.reduce((a,b)=>a+b,0)/submit.length),
    bins:gaps.map(round),JSHeapBytes:performance.memory?.usedJSHeapSize??null,GPUBytes:null};
  $('result').textContent=JSON.stringify(measure,null,2);return measure;
 }finally{busy=false;$('run').disabled=false;}
}
try{
 scene=new T.Scene();scene.background=new T.Color(0x47564b);scene.add(new T.HemisphereLight(0xfff0d0,0x677663,2.9));const sun=new T.DirectionalLight(0xffeecd,2);sun.position.set(4,5,6);scene.add(sun);
 root=new T.Group();scene.add(root);
 renderer=new T.WebGLRenderer({antialias:false});renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));
 const context=renderer.getContext();const ext=context.getExtension('WEBGL_debug_renderer_info');
 camera=new T.OrthographicCamera(-1,1,1,-1,.1,1500);host.append(renderer.domElement);
 originals=await originalModelPromise;
 window.flagEvidence={bench,state:'ready',gpu:ext?context.getParameter(ext.UNMASKED_RENDERER_WEBGL):'renderer unavailable'};
 $('status').textContent='準備完了。7フレーム間隔を計測。板状表示は布や裏面の再現ではありません。';
 make(500,'instance',true,false);draw();$('run').disabled=false;
 $('run').onclick=()=>bench(+$('n').value,$('mode').value,$('culling').checked).catch(e=>{$('status').textContent=e.message;});
 addEventListener('resize',()=>{if(!busy&&shown){resize(shown.n,shown.shorten,shown.yaw);draw();}});
}catch(e){window.flagEvidence={state:'failed',error:e.message};$('status').textContent='表示できません：'+e.message;}
