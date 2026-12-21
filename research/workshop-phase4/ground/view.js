import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
const $=id=>document.getElementById(id);
function put(el,t){el.textContent=t;return el}
const f=await fetch('placement-data.json').then(r=>{if(!r.ok)throw Error('JSON');return r.json()}).catch(e=>{put($('status'),'配置データを読み込めません。パッケージのHTTP起動とファイルの有無を確認してください。');throw e});
const n=v=>v==null?'—':(v*1000).toFixed(1), v=o=>n(o.maxGapBaseM)+' / '+n(o.maxPenetrationAnyDownfaceM);
function tr(parent,items){const r=parent.insertRow();items.forEach((u,i)=>put(i===0?r.appendChild(Object.assign(document.createElement('th'),{scope:'row'})):r.insertCell(),u));}
for(const [j,r] of f.vatOptions.entries()){
 $('option').add(new Option(r.label,j));
 tr($('rows'),[r.label,n(r.sourceProxy?.gapM)+' / '+n(r.sourceProxy?.penetrationM),v(r.contact),j===3||j===4?'支持材上面':j===5||j===7?'仮定水平面':'現在DEM']);
}
for(const str of f.limits)$('limits').append(put(document.createElement('li'),str));
const tags={RESEARCH_ONLY:'比較のみ',UNKNOWN_OVERLAPPING_TERRAIN:'重複する地表があり判定不能',UNKNOWN_NO_BASE_AT_GROUND:'低帯の面を確認できず',UNKNOWN_PARTIAL_BASE_COVERAGE:'支持面・地表の範囲不足',PENETRATION_AT_COMPARISON_TOLERANCE:'比較閾値を超える貫入',REFERENCE_OUTSIDE_CONTACT_ENVELOPE:'原点が接触域の外、または点・線接触',PARTIAL_BASE_CONTACT:'一部の底面が浮く',GEOMETRIC_CONTACT_ONLY:'比較上の幾何接触のみ'};
function section(){
 const row=f.vatOptions[+$('option').value];const k=row.contact;
 put($('metrics'),tags[k.classification]+' ｜ 浮き／貫入 '+v(k)+' mm');
 const ss=k.supportInterfaces||[];const mx=key=>Math.max(...ss.map(t=>t[key]??0));
 put($('extra'),ss.length ? '支持材下面 '+ss.length+'面の最大浮き／貫入：'+n(mx('maxGapBaseM'))+' / '+n(mx('maxPenetrationAnyDownfaceM'))+' mm。床上の接触だけでは地盤支持を判定しません。' : row.isAssumption?'独立した仮定面であり、現況を掘削・整形していません。':'実際の座標姿勢で現況DEMを照合。');
 const svg=$('section');svg.replaceChildren();
 const P=(tag,atts)=>{const node=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const [a,b] of Object.entries(atts))node.setAttribute(a,b);svg.append(node);return node;};
 const sectionRows=row.section.map(q=>[q[0],q[1],q[2],q[3]!==null&&Math.abs(q[3])<=75?q[3]:null]);
 const values=sectionRows.flatMap(q=>q.slice(1)).filter(x=>x!==null), min=Math.min(...values,-20),max=Math.max(...values,20);
 const X=x=>46+(x+.75)*320,Y=y=>204-(y-min)/(max-min)*167;
 for(let i=0;i<5;i++){const y=min+i*(max-min)/4,at=Y(y);P('line',{x1:46,y1:at,x2:526,y2:at,stroke:'#d9d2bb'});put(P('text',{x:42,y:at+3,'text-anchor':'end',fill:'#5e5d48','font-size':11}),Math.round(y));}
 for(const [j,color,dash] of [[1,'#44603b',''],[2,'#386f8f','5 3'],[3,'#a24b26','']]){
  let seg=[],flush=()=>{if(seg.length)P('polyline',{points:seg.join(' '),fill:'none',stroke:color,'stroke-width':2.5,'stroke-dasharray':dash});seg=[];};
  for(const q of sectionRows){if(q[j]===null)flush();else seg.push(X(q[0])+','+Y(q[j]));}
  flush();
 }
 put(P('text',{x:46,y:20,fill:'#5e5d48','font-size':12}),'設置高さからの差 (mm)');put(P('text',{x:522,y:234,'text-anchor':'end',fill:'#5e5d48','font-size':12}),'桶中心から東西 ±0.75 m');
}
$('option').onchange=section;section();
for(const [id,q] of Object.entries(f.placements))$('area').add(new Option(q.name+'・'+q.type,id));
let renderer;try{renderer=new T.WebGLRenderer({antialias:true});}catch(e){put($('status'),'WebGL 2未起動。断面・数値は引き続き閲覧できます。');throw e;}
const sc=new T.Scene();sc.background=new T.Color('#d8e5ce');sc.add(new T.HemisphereLight('#fff4dc','#53594b',3));const light=new T.DirectionalLight('#fff1de',2);light.position.set(-4,7,5);sc.add(light);
const view=$('view');view.append(renderer.domElement);renderer.setPixelRatio(Math.min(1.5,devicePixelRatio));const camera=new T.PerspectiveCamera(39,1,.03,150), controls=new OrbitControls(camera,renderer.domElement);
const root=new T.Group();sc.add(root);let dirty=true;const draw=()=>dirty=true;controls.addEventListener('change',draw);
function size(){renderer.setSize(view.clientWidth,view.clientHeight,false);camera.aspect=view.clientWidth/view.clientHeight;camera.updateProjectionMatrix();draw();}
new ResizeObserver(size).observe(view);renderer.setAnimationLoop(()=>{if(dirty){dirty=false;renderer.render(sc,camera);}});
function home(){camera.position.set(4.1,3.1,4.2);controls.target.set(.50,.22,-.03);controls.update();draw();}
$('home').onclick=home;home();
let sequence=0,ownedTerrain;
const loader=new GLTFLoader(),material=new T.MeshStandardMaterial({color:'#a1ac79',side:T.DoubleSide});
async function display(){
 const i=++sequence,id=$('area').value,r=f.placements[id], tb=$('props');tb.replaceChildren();root.clear();ownedTerrain?.dispose();
 put($('status'),r.name+'・'+r.type+'（展示仮説）｜照合表を表示中');
 const geometry=new T.BufferGeometry();geometry.setAttribute('position',new T.Float32BufferAttribute(r.terrainTriangles.flat(),3));geometry.computeVertexNormals();ownedTerrain=geometry;root.add(new T.Mesh(geometry,material));draw();
 for(const p of r.objects){
  tr(tb,[p.id,v(p.contact),p.collisionBroadPhase.join('・')|| (p.footprintMayOverlapR7ReferenceEnvelope?'R7仮施設近接':'候補なし'),p.minCentroidToSchematicLinkM.toFixed(1)+' m']);
 }
 const loaded=await Promise.allSettled(r.objects.map(async p=>{
    const model=(await loader.loadAsync('../phase3/assets/'+p.file)).scene;
    if(i!==sequence)return;
    model.position.fromArray(p.translation.map((u,j)=>u-r.origin[j]));root.add(model);
 }));
 if(i!==sequence)return;
 const bad=loaded.filter(z=>z.status==='rejected').length;
 put($('status'),r.name+'・'+r.type+'（展示仮説）｜3D '+(r.objects.length-bad)+'/'+r.objects.length+(bad?'、欠落したモデルあり':'表示'));
 window.workshopGroundState={id,rendered:r.objects.length-bad,expected:r.objects.length};
 draw();
}
$('area').onchange=display;display();
