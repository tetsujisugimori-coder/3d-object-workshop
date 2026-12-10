import {keepDetail} from './lod-policy.js';
import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
const $=id=>document.getElementById(id), now=()=>performance.now(), host=$('view'), round=n=>Math.round(n*100)/100;
const counts=[1,10,100,500,1000,3000,5000,10000], modes=['individual','instance','merge','light','lod','lod-stable','cull'];
const assets={
 flag:['../phase3/flags/asset.glb',null],
 crate:['../phase3/assets/HOBJ-001-display.glb','../phase3/assets/HOBJ-001-light.glb'],
 bucket:['../phase3/assets/HOBJ-002-display.glb','../phase3/assets/HOBJ-002-light.glb'],
 basket:['../phase3/assets/HOBJ-004-display.glb','../phase3/assets/HOBJ-004-light.glb'],
 bale:['../phase3/assets/HOBJ-003-display.glb','../phase3/assets/HOBJ-003-light.glb'],
 fence:[],tree:[],stone:[]
};
let renderer,gl,timer,debug,root,scene,cam,ready=false,stopped=false,lost=false,busy=false;
const cache=new Map(),passed=new Map(),history=[];
const triangle=g=>(g.index?.count??g.attributes.position.count)/3;
const sum=arr=>arr.reduce((a,b)=>a+b,0);
const sorted=arr=>[...arr].sort((a,b)=>a-b);
const quantile=(arr,p)=>arr.length?round(sorted(arr)[Math.ceil(arr.length*p)-1]):null;
const jsBytes=()=>performance.memory?.usedJSHeapSize??null;
const ident=new T.Matrix4();
const mats=Object.fromEntries(Object.entries({cloth:0xf6af6e,pole:0x6b4327,leaf:0x728140,rock:0xa49e8c}).map(([name,color])=>[name,new T.MeshStandardMaterial({color,side:name==='cloth'?T.DoubleSide:T.FrontSide})]));
function part(geometry,material,x=0,y=0,z=0){return {geometry,material,matrix:new T.Matrix4().makeTranslation(x,y,z)}}
function proxy(kind,low){
 if(kind==='flag')return [part(new T.BoxGeometry(.033,2.85,.033),mats.pole,0,1.425),part(new T.PlaneGeometry(.77,1.1),mats.cloth,.42,2.13)];
 if(kind==='fence')return [part(new T.BoxGeometry(.13,1.16,.13,low?1:2,1,1),mats.pole,-.45,.58),part(new T.BoxGeometry(.13,1.16,.13,low?1:2,1,1),mats.pole,.45,.58),...Array.from({length:low?1:2},(_,i)=>part(new T.BoxGeometry(.94,.11,.1),mats.pole,0,.28+i*.45))];
 if(kind==='tree')return [part(new T.CylinderGeometry(.06,.1,1.45,low?4:9),mats.pole,0,.725),part(new T.ConeGeometry(.59,1.37,low?4:13),mats.leaf,0,1.54),...(low?[]:[part(new T.ConeGeometry(.43,1.22,11),mats.leaf,0,2.03)])];
 if(kind==='stone')return [part(new T.IcosahedronGeometry(.32,low?0:2).scale(1,.63,.89),mats.rock,0,.2)];
 throw Error('模型種別が不正');
}
async function load(url,kind){
 const start=now(), res=await fetch(url);
 if(!res.ok)throw Error('模型取得失敗: '+res.status);
 const buf=await res.arrayBuffer();
 const sha=globalThis.crypto?.subtle?Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',buf)),v=>v.toString(16).padStart(2,'0')).join(''):null;
 const object=(await new GLTFLoader().parseAsync(buf,'')).scene;
 object.updateMatrixWorld(true);const parts=[];
 object.traverse(mesh=>{if(mesh.isMesh){
  if(Array.isArray(mesh.material)||!mesh.geometry.attributes.normal||mesh.material.map)throw Error('この試作で未対応の複数材質・法線なし・テクスチャ付きメッシュ');
  parts.push({geometry:mesh.geometry,material:mesh.material,matrix:mesh.matrixWorld.clone()});
 }});
 if(!parts.length)throw Error('部材なし');
 if(kind==='flag'&&(buf.byteLength!==54672||(sha&&sha!=='02d79f8e1c9a4d7d111f25581e11070dea8734dd8d351572e38e7b84df879d17')||parts.length!==22||sum(parts.map(p=>triangle(p.geometry)))!==2180))throw Error('旗の固定条件不一致');
 return {parts,info:{url,bytes:buf.byteLength,sha,fetchParseAndHashMs:round(now()-start)}};
}
async function models(kind){
 if(!Object.hasOwn(assets,kind))throw Error('模型種別が不正');
 if(!cache.has(kind)){
 const begin=now(), pair=assets[kind];
 const hi=pair[0]?await load(pair[0],kind):{parts:proxy(kind,false),info:{synthetic:true}};
 const lo=pair[1]?await load(pair[1],kind):{parts:proxy(kind,true),info:{synthetic:true}};
 cache.set(kind,{hi,lo,firstLoadMs:round(now()-begin)});
 }
 return cache.get(kind);
}
function range(n){return Math.ceil(Math.sqrt(n))}
function layout(n){const w=range(n), rows=Math.ceil(n/w);return Array.from({length:n},(_,i)=>new T.Vector3((i%w-(w-1)/2)*1.95,0,(Math.floor(i/w)-(rows-1)/2)*1.95))}
function camera(n,moving,t){
 const ar=host.clientWidth/Math.max(host.clientHeight,1), width=Math.max(5,range(n)*3/Math.min(1,ar)), view=moving?width*.52:width;
 Object.assign(cam,{left:-view*ar/2,right:view*ar/2,top:view/2,bottom:-view/2});
 const theta=.65+(moving?.85*Math.sin(t*.14):0), target=moving?width*.11*Math.sin(t*.11):0;
 cam.position.set(Math.sin(theta)*width*.70+target,width*.67,Math.cos(theta)*width*.70);
 cam.lookAt(target,.8,0);cam.updateProjectionMatrix();cam.updateMatrixWorld();
}
function cameraThreshold(n){return Math.max(3,range(n)*3)*1.20}
function release(){
 root.traverse(o=>{
  if(o.userData.ownedGeom)o.geometry.dispose();
  if(o.isInstancedMesh)o.dispose();
 });
 root.clear();
}
const materialize=(p,position)=>new T.Matrix4().makeTranslation(position.x,position.y,position.z).multiply(p.matrix);
function mergeGeometry(part,poses){
 // Fixed no-map assets only. Expand triangle vertices; apply normal matrix. Same material as individual.
 const g=part.geometry, src=g.attributes.position,norm=g.attributes.normal, ind=g.index,k=ind?.count??src.count;
 const pos=new Float32Array(poses.length*k*3), no=new Float32Array(pos.length);
 const v=new T.Vector3(), b=new T.Vector3(), nmat=new T.Matrix3();let j=0;
 for(const p of poses){
  const m=materialize(part,p);nmat.getNormalMatrix(m);
  for(let i=0;i<k;i++){
   const ix=ind?ind.getX(i):i;v.fromBufferAttribute(src,ix).applyMatrix4(m);b.fromBufferAttribute(norm,ix).applyNormalMatrix(nmat);
   pos.set([v.x,v.y,v.z],j);no.set([b.x,b.y,b.z],j);j+=3;
  }
 }
 return new T.BufferGeometry().setAttribute('position',new T.BufferAttribute(pos,3)).setAttribute('normal',new T.BufferAttribute(no,3));
}
function add(parts,points,tech,cull){
 let bufferBytes=0;
 if(!points.length)return bufferBytes;
 for(const p of parts){
  if(tech==='individual'){
   for(const v of points){const mesh=new T.Mesh(p.geometry,p.material);mesh.matrixAutoUpdate=false;mesh.matrix.copy(materialize(p,v));mesh.frustumCulled=cull;root.add(mesh);}
  }else if(tech==='instance'){
   const mesh=new T.InstancedMesh(p.geometry,p.material,points.length);
   for(let i=0;i<points.length;i++)mesh.setMatrixAt(i,materialize(p,points[i]));
   mesh.instanceMatrix.needsUpdate=true;mesh.frustumCulled=false;root.add(mesh);bufferBytes+=mesh.instanceMatrix.array.byteLength;
  }else{
   const g=mergeGeometry(p,points),mesh=new T.Mesh(g,p.material);mesh.frustumCulled=false;mesh.userData.ownedGeom=true;
   root.add(mesh);bufferBytes+=g.attributes.position.array.byteLength+g.attributes.normal.array.byteLength;
  }
 }
 return bufferBytes;
}
function splitLOD(points,n,previous){const edge=cameraThreshold(n);return points.map((p,i)=>keepDetail(cam.position.distanceTo(p),edge,previous?.[i]));}
const verticesOf=p=>sum(p.map(q=>q.geometry.attributes.position.count));
const trianglesOf=p=>sum(p.map(q=>triangle(q.geometry)));
function policy({kind,n,mode,moving},set){
 const hi=set.hi.parts,lo=set.lo.parts, group=mode==='light'?lo:hi;
 if(counts.indexOf(n)<0||!modes.includes(mode))throw Error('条件が不正');
 // Worst-case for LOD uses whichever geometry is larger.
 const maxTriangles=n*((mode==='lod'||mode==='lod-stable')?Math.max(trianglesOf(hi),trianglesOf(lo)):trianglesOf(group));
 if(maxTriangles>8_000_000)throw Error('停止: 1フレーム800万三角形上限');
 if((mode==='individual'||mode==='cull')&&hi.length*n>70_000)throw Error('停止: 70,000 個別描画上限');
 if(mode==='merge'&&maxTriangles*3*24>96*1024*1024)throw Error('停止: 統合バッファ96 MiB上限');
 const rank=counts.indexOf(n), key=[kind,mode,+moving].join('/');
 if(n>=500&&rank>0&&(passed.get(key)??0)<counts[rank-1])throw Error('停止: 同一条件の直前規模を先に実行（'+counts[rank-1]+'）');
 return key;
}
function gpuInfo(){
 const name=debug?gl.getParameter(debug.UNMASKED_RENDERER_WEBGL):null;
 return {renderer:name, vendor:debug?gl.getParameter(debug.UNMASKED_VENDOR_WEBGL):null,
  classification:name?(/SwiftShader|llvmpipe|WARP|software|lavapipe|softpipe/i.test(name)?'software':'renderer-reported; physical origin needs separate evidence'):'unknown',
  api:gl.getParameter(gl.VERSION),gpuTimerAvailable:!!timer,screen:[screen.width,screen.height],dpr:devicePixelRatio,ua:navigator.userAgent,platform:navigator.platform,
  viewport:[innerWidth,innerHeight],canvas:[renderer.domElement.width,renderer.domElement.height]};
}
const raf=()=>new Promise((resolve,reject)=>{
 const id=requestAnimationFrame(t=>{clearTimeout(guard);resolve(t);});
 const guard=setTimeout(()=>{cancelAnimationFrame(id);reject(Error('停止: 前面フレームが2秒以内に得られません'));},2000);
});
async function bench(input){
 if(!ready||busy)throw Error('準備中または実行中');
 const {kind,n,mode,moving=false,diagnosticQuick=false}=input;
 busy=true;stopped=false;$('run').disabled=true;$('stop').disabled=false;
 const start=now(), memBefore=jsBytes(),queries=[];
 let ownedBytes=0, prev='', switches=0, previousMask, transitions=0;
 try{
  const alreadyCached=cache.has(kind), data=await models(kind), key=policy({kind,n,mode,moving},data);
  const hi=data.hi.parts,lo=data.lo.parts,highTri=trianglesOf(hi),lowTri=trianglesOf(lo);
  const points=layout(n);
  const rAF=[],submits=[],frames=[],gpuMs=[];
  let setupMs=0;
  // No scene helpers: calls and triangles count only submitted model meshes.
  const warmup=diagnosticQuick?2:12, framesWanted=diagnosticQuick?8:46;
  for(let i=0;i<framesWanted;i++){
   const t=await raf(); if(stopped||lost||document.hidden||now()-start>18000)throw Error('停止: 手動・GL消失・背面化・18秒上限');
   camera(n,moving,i);const startSubmit=now();
   const mask=(mode==='lod'||mode==='lod-stable')?splitLOD(points,n,mode==='lod-stable'?previousMask:undefined):null;
   if(mask&&previousMask) transitions+=mask.filter((v,j)=>v!==previousMask[j]).length;
   previousMask=mask;
   const signature=mask?.map(x=>+x).join('')??'static';
   const highN=mask?mask.filter(Boolean).length:mode==='light'?0:n, lowN=n-highN;
   if(prev!==signature){
    const re=now();release();ownedBytes=0;
    if((mode==='lod'||mode==='lod-stable')){
     ownedBytes+=add(hi,points.filter((_,j)=>mask[j]),'instance',false);
     ownedBytes+=add(lo,points.filter((_,j)=>!mask[j]),'instance',false);
    }else ownedBytes=add(mode==='light'?lo:hi,points,mode==='merge'?'merge':mode==='individual'||mode==='cull'?'individual':'instance',mode==='cull');
    if(i===0)setupMs=round(now()-re);else switches++;
    prev=signature;
   }
   const q=timer&&i>=warmup&&i<framesWanted-4?gl.createQuery():null;
   if(q)gl.beginQuery(timer.TIME_ELAPSED_EXT,q);
   const rstart=now();
   renderer.render(scene,cam);
   const submit=now()-rstart;
   if(q){gl.endQuery(timer.TIME_ELAPSED_EXT);queries.push(q);}
   if(timer&&gl.getParameter(timer.GPU_DISJOINT_EXT)){
    for(const x of queries.splice(0))gl.deleteQuery(x);
    gpuMs.length=0;
   }else if(timer)while(queries.length&&gl.getQueryParameter(queries[0],gl.QUERY_RESULT_AVAILABLE)){
    const get=queries.shift();gpuMs.push(round(gl.getQueryParameter(get,gl.QUERY_RESULT)/1e6));gl.deleteQuery(get);
   }
   const r=renderer.info.render, authored=highN*highTri+lowN*lowTri;
   const expectedCalls=mode==='individual'||mode==='cull'?hi.length*n:(mode==='lod'||mode==='lod-stable')?(highN?hi.length:0)+(lowN?lo.length:0):mode==='light'?lo.length:hi.length;
   if(r.triangles>authored||r.calls>expectedCalls||(mode!=='cull'&&(r.triangles!==authored||r.calls!==expectedCalls)))throw Error('投入カウンター不一致');
   if(gl.isContextLost()||gl.getError()!==gl.NO_ERROR)throw Error('停止: WebGLエラー');
   if(i>=warmup){rAF.push(t);submits.push(submit);
    frames.push({calls:r.calls,triangles:r.triangles,expectedCalls,authored,highN,lowN,updateAndSubmitMs:round(now()-startSubmit),
     camera:cam.position.toArray().map(round),candidateExtraBufferBytes:ownedBytes,authoredVertexRecords:highN*verticesOf(hi)+lowN*verticesOf(lo)});}
   if(now()-startSubmit>2000)throw Error('停止: 1フレーム2秒上限');
  }
  const gaps=rAF.slice(1).map((t,i)=>t-rAF[i]),mean=sum(gaps)/gaps.length;
  const result={schema:'workshop5-ij-1',timestamp:new Date().toISOString(),kind,n,mode,moving,diagnosticQuick,env:gpuInfo(),
   assets:{hi:data.hi.info,lo:data.lo.info,highTri,lowTri,loadPreviouslyCached:alreadyCached,assetInitialLoadMs:data.firstLoadMs},
   warmup,measuredFrameCount:frames.length,setupMs,trialMs:round(now()-start),frames,lodRebuilds:switches,lodTransitions:transitions,frameMedianMs:quantile(gaps,.5),frameP95Ms:quantile(gaps,.95),frameP99Ms:quantile(gaps,.99),frameIntervalsMs:gaps.map(round),
   rafThroughputFps:round(1000/mean),cpuSubmitMedianMs:quantile(submits,.5),cpuSubmitP95Ms:quantile(submits,.95),cpuSubmitP99Ms:quantile(submits,.99),cpuSubmitMs:submits.map(round),gpuTimerMedianMs:quantile(gpuMs,.5),gpuTimerP95Ms:quantile(gpuMs,.95),gpuTimerP99Ms:quantile(gpuMs,.99),gpuTimerMs:gpuMs,
   jsHeapBeforeBytes:memBefore,jsHeapAfterBytes:jsBytes(),gpuMemoryBytes:null,qualitativeNotes:null};
  passed.set(key,Math.max(n,passed.get(key)??0));history.push(result);
  $('result').textContent=JSON.stringify({...result,frames:result.frames[0], frameIntervalsMs:undefined,cpuSubmitMs:undefined,gpuTimerMs:undefined},null,2);
  $('status').textContent='計測完了。原票JSONには全計測フレームを保存します。';return result;
 }catch(e){history.push({timestamp:new Date().toISOString(),...input,status:'NOT_RUN_OR_ABORTED',reason:String(e.message),env:gpuInfo()});release();throw e;}
 finally {for(const q of queries)gl.deleteQuery(q);busy=false;$('run').disabled=!ready||lost;$('stop').disabled=true;}
}
try{
 scene=new T.Scene();scene.background=new T.Color(0x556658);
 root=new T.Group();scene.add(root,new T.HemisphereLight(0xffead0,0x60776b,2.65));
 const sun=new T.DirectionalLight(0xffe1a8,2.2);sun.position.set(3,5,4);scene.add(sun);
 cam=new T.OrthographicCamera(-1,1,1,-1,.1,2000);
 renderer=new T.WebGLRenderer({antialias:false,powerPreference:'default'});renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));
 host.append(renderer.domElement);gl=renderer.getContext();
 debug=gl.getExtension('WEBGL_debug_renderer_info');timer=gl.getExtension('EXT_disjoint_timer_query_webgl2');
 const resize=()=>renderer.setSize(host.clientWidth,host.clientHeight,false);
 resize();addEventListener('resize',()=>{if(!busy)resize();else stopped=true;});
 renderer.domElement.addEventListener('webglcontextlost',()=>{lost=true;ready=false;$('run').disabled=true;$('status').textContent='WebGLコンテキスト喪失。再読み込みして最小条件から再開してください。';});
 ready=true;$('run').disabled=false;$('status').textContent='準備完了｜'+(gpuInfo().renderer??'レンダラー詳細取得不可');
 window.bv={bench,gpuInfo,history};
 $('run').onclick=()=>bench({kind:$('kind').value,n:+$('count').value,mode:$('mode').value,moving:$('motion').value==='1'}).catch(e=>{$('status').textContent=e.message;});
 $('stop').onclick=()=>{stopped=true;};
 $('save').onclick=()=>{const u=URL.createObjectURL(new Blob([JSON.stringify({schema:'workshop5-ij-1',savedAt:new Date().toISOString(),rows:history},null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=u;a.download='Workshop5-IJ.json';a.click();setTimeout(()=>URL.revokeObjectURL(u),1500);};
}catch(e){$('status').textContent='計測器を初期化できません: '+e.message;window.bv={error:e.message};}
