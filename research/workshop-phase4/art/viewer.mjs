import * as T from 'three';
import {GLTFLoader} from './vendor/examples/jsm/loaders/GLTFLoader.js';
import {OrbitControls} from './vendor/examples/jsm/controls/OrbitControls.js';
const q=(x)=>document.querySelector(x);
const cat=await fetch('./catalog.json').then(r=>{if(!r.ok)throw Error('台帳取得失敗');return r.json()});
const past={
 pot:['鍋','W3-pot'],jar:['甕','W3-jar'],mortar:['臼杵','W3-mortar'],rain:['蓑笠','W3-rainwear'],sandals:['草鞋','W3-sandal'],frame:['背負子','W3-frame'],bale:['米俵','HOBJ-003'],crate:['木箱','HOBJ-001'],basket:['竹籠','HOBJ-004'],vat:['貯水桶','AGAV-water-vat'],pole:['天秤棒','AGAV-carrying-pole'],ladle:['柄杓','hishaku',true],pail:['手桶','teoke',true],stave:['結桶','HOBJ-002']
};
const modes={
 outdoor:['屋外炊事場','薪束は竈の横、鍋と手桶は水から加熱へ移る動線上に。臼は火元の作業と交差しない位置に離した。',[['kamado',0,-.53],['bundle',.92,-.60],['pot',-.55,-.62],['pail',-.85,.19],['mortar',.84,.5],['basket',-.05,.70]]],
 indoor:['建物内の炊事・食事','炉を中心に、膳・椀と冷えた道具を座る側に。熱源との距離は展示上の区別であり建物の各種安全条件ではない。',[['irori',0,-.48],['pot',.80,-.45],['tray',0,.50],['bowl',-.05,.55,.10],['plate',.15,.46,.10],['jar',-.97,-.62],['mat',.69,.55]]],
 water:['水場','貯水桶の隣に水を移すための手桶と柄杓。甕は別保管の仮説として奥に。',[['vat',-.45,-.37],['jar',.50,-.49],['pail',.44,.34],['ladle',-.45,.61]]],
 storage:['兵糧保管','用途の異なる容器群を壁際に寄せ、手前を取り出し・点検側として空けた。',[['crate',-.69,-.51],['bale',.10,-.60],['bale',.89,-.60],['jar',-.70,.36],['basket',.21,.19]]],
 carry:['物資運搬準備','背負子と天秤棒を別の運搬方法として並べ、俵・桶の手前側に持ち上げる空間を設けた。',[['frame',-.78,-.40],['bale',.05,-.40],['stave',.82,-.48],['pole',.0,.45],['sandals',-.63,.17]]],
 rest:['休息・身支度','敷物・腰掛けと草鞋を近づけ、火鉢は隣の場とした。位置や季節は展示上の仮説。',[['mat',.26,-.38],['bench',-.76,-.51],['sandals',-.04,.37],['rain',.88,.38],['brazier',-.55,.53]]]
};
Object.entries(cat).forEach(([id,v])=>modes[id]=[v.name,v.note,[[id,0,0]]]);
const sel=q('#scene');for(const [id,[name]] of Object.entries(modes)){const o=new Option(name,id);sel.add(o)}
const scene=new T.Scene();scene.background=new T.Color(0x30372e);
const camera=new T.PerspectiveCamera(41,1,.025,80);const area=q('#view');
let r;
try{r=new T.WebGLRenderer({antialias:true,alpha:false});}catch(e){q('#status').textContent='この端末ではWebGLの初期化に失敗しました。実レンダーは下の制作ノートから閲覧できます。';throw e;}
r.setPixelRatio(Math.min(devicePixelRatio,1.5));r.outputColorSpace=T.SRGBColorSpace;r.toneMapping=T.ACESFilmicToneMapping;r.toneMappingExposure=1.23;area.append(r.domElement);
const ctl=new OrbitControls(camera,r.domElement);ctl.enableDamping=true;ctl.maxPolarAngle=1.56;ctl.minDistance=.17;ctl.maxDistance=14;
scene.add(new T.HemisphereLight(0xffeed3,0x60715a,2.0));
for(const [x,y,z,i] of [[-3,4,4,2.7],[3,2,-4,1.85]]){const l=new T.DirectionalLight(0xffebcf,i);l.position.set(x,y,z);scene.add(l);}
const stage=new T.Mesh(new T.BoxGeometry(3.55,.05,2.4),new T.MeshStandardMaterial({color:0x716147,roughness:.94}));stage.position.y=-.026;scene.add(stage);
const room=new T.Group();scene.add(room);const wood=new T.MeshStandardMaterial({color:0x504233,roughness:.93});
function plank(x,y,z,w,h,d){const m=new T.Mesh(new T.BoxGeometry(w,h,d),wood);m.position.set(x,y,z);room.add(m);}
for(let i=0;i<7;i++)plank(-1.38+i*.45,.36,-1.11,.427,.72,.032);
for(const x of [-1.63,-.53,.56,1.59])plank(x,.39,-1.09,.04,.78,.064);
room.visible=false;
const grid=new T.GridHelper(5,10,0xad9368,0x71654d);grid.position.y=-.04;scene.add(grid);
const loader=new GLTFLoader();
let group,token=0,items=[],latest=null,spread=false,working=false,baseline=[];
function closeCamera(near=false){
 const single=items.length===1,b=group&&new T.Box3().setFromObject(group),sz=b&&!b.isEmpty()?b.getSize(new T.Vector3()):null;
 const t=single&&sz?Math.max(.25,Math.max(sz.x,sz.y,sz.z)*(near?.85:1.7)):near?.85:2.45;
 camera.position.set(t*1.04,t*.86,t*1.18);
 ctl.target.set(0,single&&sz?sz.y*.42:.18,0);ctl.update();
}
function free(tree){tree?.traverse(o=>{if(o.isMesh){o.geometry?.dispose();for(const m of (Array.isArray(o.material)?o.material:[o.material]))m?.dispose()}});}
function showPlan(rows){
 const esc=(s)=>String(s).replace(/[&<>"']/g,'');
 q('#plan').innerHTML='<rect x="5" y="5" width="240" height="170" rx="5" fill="#182219"/><path d="M5 90h240 M125 5v170 M61 5v170 M189 5v170 M5 26h240 M5 154h240" stroke="#667453" stroke-width="1"/>'+rows.map(([id,x,z],i)=>`<g transform="translate(${125+64*x},${90+64*z})"><title>${esc(cat[id]?.name||past[id][0])}</title><circle r="8" fill="#efce8b"/><text x="0" y="4" text-anchor="middle" fill="#172018" font-size="12">${i+1}</text></g>`).join('');
}
function sourceLink(id){const v=cat[id];if(v)return v.level;return '第3次固定版から再利用';}
function finish(){
 const choice=q('#material').value==='study';
 for(const [m,base] of baseline){m.color.copy(base.color);m.roughness=base.r;
 if(choice){if(m.name.includes('素木')||m.name.includes('旧木')){m.color.multiplyScalar(.71);m.roughness=.52;}if(m.name.includes('焼締')){m.color.lerp(new T.Color('#733a25'),.24);m.roughness=.31;}if(m.name.includes('煤'))m.roughness=1;}
 }
}
async function display(){
 const v=++token; working=true;latest=null;spread=false;q('#explode').setAttribute('aria-pressed','false');const quality=q('#quality').value,[title,story,rows]=modes[sel.value];q('#status').dataset.state='loading';q('#status').textContent='資産を読み込み中…';q('#name').textContent=title;q('#story').textContent=story;
 q('#item-list').replaceChildren(...rows.map(([id])=>{const li=document.createElement('li');li.textContent=(cat[id]?.name||past[id][0])+' · '+sourceLink(id);return li}));showPlan(rows);
 const next=new T.Group();const objects=await Promise.allSettled(rows.map(async ([id,x,z,h=0])=>{
  const p=past[id], file=p?(p[2]?p[1]+'.glb':p[1]+'-'+quality+'.glb'):id+(quality==='light'?'-lite':'')+'.glb';
  const model=(await loader.loadAsync((p?'../phase3/assets/':'./models/')+file)).scene;
  const bounds=new T.Box3().setFromObject(model);
  if(bounds.isEmpty())throw Error('有効な形状を持たない資産');
  model.position.set(x,h-bounds.min.y-.001,z);return model;
 }));
 objects.forEach(o=>{if(o.status==='fulfilled')next.add(o.value)});
 if(v!==token){free(next);return;}
 const failed=objects.filter(o=>o.status==='rejected').length;
 if(group){scene.remove(group);free(group);}scene.add(next);group=next;items=next.children;
 baseline=[];
 group.traverse(o=>{if(o.isMesh){for(const m of (Array.isArray(o.material)?o.material:[o.material]))if(m.color&&!baseline.some(([x])=>x===m))baseline.push([m,{color:m.color.clone(),r:m.roughness}]);o.userData.home=o.position.clone();}});
 room.visible=sel.value==='indoor';stage.material.color.set(sel.value==='indoor'?0x75624b:0x716147);
 finish();closeCamera();working=false;r.render(scene,camera);q('#status').textContent=failed?`${failed}件の資産が読めません。再選択で再試行できます。残り${items.length}件を表示中。`:`${items.length}件 · 描画呼出 ${r.info.render.calls} · 三角形 ${r.info.render.triangles.toLocaleString()}（台・補助線を含む）`;q('#status').dataset.state=failed?'error':'ready';
}
function size(){const {width,height}=area.getBoundingClientRect();camera.aspect=width/height;camera.updateProjectionMatrix();r.setSize(width,height);}
new ResizeObserver(size).observe(area);size();closeCamera();
r.setAnimationLoop(()=>{ctl.update();r.render(scene,camera)});
q('#reset').onclick=()=>closeCamera();q('#near').onclick=()=>closeCamera(true);
q('#material').onchange=finish;q('#scene').onchange=q('#quality').onchange=display;
q('#explode').onclick=()=>{
 if(working||!group)return;spread=!spread;q('#explode').setAttribute('aria-pressed',String(spread));
 group.updateMatrixWorld(true);
 items.forEach((root,ix)=>{let i=0;root.traverse(o=>{if(o.isMesh){o.position.copy(o.userData.home);if(spread){const a=i*2.399+ix;const d=.038+Math.min(i,6)*.025;o.position.x+=d*Math.cos(a);o.position.z+=d*Math.sin(a);o.position.y+=.02*i/Math.max(1,i*.06)}i++;}});});
};
q('#measure').onclick=async()=>{
 if(working||!group||q('#status').dataset.state!=='ready')return;
 const source=token,frames=[];const t0=performance.now();let last=t0;for(let i=0;i<90;i++){await new Promise(requestAnimationFrame);const t=performance.now();if(i>9)frames.push(t-last);last=t;if(source!==token)return;}
 frames.sort((a,b)=>a-b);latest={scene:sel.value,quality:q('#quality').value,drawCalls:r.info.render.calls,triangles:r.info.render.triangles,frameP50:frames[Math.floor(frames.length*.5)],frameP95:frames[Math.floor(frames.length*.95)],frames:frames.length,userAgent:navigator.userAgent,width:area.clientWidth,height:area.clientHeight};
 q('#status').textContent=`${latest.triangles.toLocaleString()}三角形 · ${latest.drawCalls}呼出 · フレーム中央値 ${latest.frameP50.toFixed(1)} ms（画面更新間隔、GPU時間ではない）`;
};
q('#save').onclick=()=>{if(!latest){q('#status').textContent='計測ボタンで結果を作成してください。';return;}const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(latest,null,2)],{type:'application/json'}));a.download='workshop4-frame.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);};
window.__art4={scene,r,modes,get data(){return latest},get itemGroup(){return group}};
await display();
