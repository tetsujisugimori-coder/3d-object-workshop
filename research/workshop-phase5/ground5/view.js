'use strict';
const $=id=>document.getElementById(id);
const svg=(id,els)=>$(id).innerHTML=els.join('');
const mm=n=>Number.isFinite(n)?(Math.abs(n)*1000).toFixed(2):'UNKNOWN';
const slope=n=>Number.isFinite(n)?(100*n).toFixed(2)+'%':'UNKNOWN';
const metric=(d,k)=>mm(d[k]);
const color=(v,t=.005)=> v>t?'#59bfef':v< -t?'#f37777':'#95dfa6';
let row=0,az=.48,data;
function draw3d(o){
 const c=$('scene'),ctx=c.getContext('2d'),W=c.width,H=c.height;
 ctx.fillStyle='#1b252d';ctx.fillRect(0,0,W,H);
 const f=data.plan.candidateGroundViewOrigin, shift=o.xyz.map((v,i)=>v-f[i]), near=data.plan.terrainTriangles.filter(tri=>tri.every(p=>Math.abs(p[0]-shift[0])<2.5&&Math.abs(p[2]-shift[2])<2.5));
 const frame=p=>{let [x,y,z]=p;return [x*Math.cos(az)-z*Math.sin(az),y,x*Math.sin(az)+z*Math.cos(az)]};
 const cut=([x,y,z])=>[W/2+x*120,H*.67-y*120+z*53];
 const arr=[], push=(mesh,col,edge)=>mesh.forEach(v=>{
  const p=v.map(frame);
  arr.push({p,depth:p.reduce((s,q)=>s+q[2]+q[1]*.6,0)/3,col,edge});
 });
 push(near.map(t=>t.map(p=>p.map((j,i)=>j-shift[i]))),'#63745b','#52654d');
 const sup=o.plot.supportSurface;
 if(sup){const x=sup.spanM/2,y=-sup.thicknessM;push([[[-x,0,-x],[x,0,-x],[x,0,x]],[[-x,0,-x],[x,0,x],[-x,0,x]],[[x,0,-x],[x,y,-x],[x,y,x]],[[x,0,-x],[x,y,x],[x,0,x]]],'#987ebc','#786897');}
 const mesh=data.sceneVatTriangles;
 mesh.forEach((t,i)=>{
  const a=t[1].map((j,k)=>j-t[0][k]),b=t[2].map((j,k)=>j-t[0][k]),nn=[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],n=Math.hypot(...nn)||1;
  const l=.62+.27*Math.max(-.3,Math.min(1,(nn[0]*.2+nn[1]*.8-nn[2]*.5)/n));
  push([t],`rgb(${Math.round(228*l)} ${Math.round(176*l)} ${Math.round(119*l)})`,null);
 });
 arr.sort((a,b)=>a.depth-b.depth);
 for(const {p,col,edge} of arr){ctx.beginPath();for(const [i,q] of p.map(cut).entries())i?ctx.lineTo(...q):ctx.moveTo(...q);ctx.closePath();ctx.fillStyle=col;ctx.fill();ctx.strokeStyle=edge||col;ctx.lineWidth=.7;ctx.stroke();}
}
function draw(o){
 const r=o.detailed,s=o.support;
 $('finding').textContent=`通常版：浮き ${metric(r,'maxGapBaseM')} mm、貫入 ${metric(r,'maxPenetrationAnyDownfaceM')} mm。軽量版：${metric(o.light,'maxGapBaseM')} / ${metric(o.light,'maxPenetrationAnyDownfaceM')} mm。${s?' 支持面下：浮き '+metric(s,'maxGapBaseM')+' mm、貫入 '+metric(s,'maxPenetrationAnyDownfaceM')+' mm。':''} ${o.note}`;
 draw3d(o);
 const fx=x=>(230+x*325).toFixed(2), fz=z=>(180+z*325).toFixed(2);
 svg('contacts',[
  '<rect width="460" height="375" fill="#1b252d"/>',
  '<path d="M40 180H420 M230 22V342" stroke="#72909e" stroke-dasharray="3 4"/>',
  '<text fill="#d4ebef" x="300" y="360">東 +X / 南 +Z</text>',
  ...o.plot.trianglesXZ.map(t=>`<polygon points="${t.map(([x,z])=>fx(x)+','+fz(z)).join(' ')}" fill="#55483a" stroke="#715e43" stroke-width=".65"/>`),
  ...o.plot.clearance.map(([x,z,v])=>`<circle fill="${color(v)}" cx="${fx(x)}" cy="${fz(z)}" r="2"/>`)
 ]);
 const height=Math.max(100,...o.plot.terrainProfile.flatMap(x=>x.slice(1).filter(Number.isFinite).map(Math.abs)));
 const xp=x=>250+245*x,yp=y=>96-(y/height)*71;
 function path(i){let open=false;return o.plot.terrainProfile.map(q=>{if(!Number.isFinite(q[i])){open=false;return ''}const p=(open?'L':'M')+xp(q[0]).toFixed(2)+' '+yp(q[i]).toFixed(2);open=true;return p}).join(' ')}
 svg('profile',[
 '<rect width="500" height="200" fill="#1b252d"/>',
 '<path stroke="#9eaeb6" stroke-dasharray="4 4" d="M50 96H450"/>',
 `<text fill="#ddebf0" x="8" y="22">±${height.toFixed(0)} mm</text><text fill="#ddebf0" x="24" y="185">−0.8m</text><text fill="#ddebf0" x="420" y="185">+0.8m</text>`,
 `<path d="${path(1)}" stroke="#b2cc8e" fill="none" stroke-width="3"/><path d="${path(2)}" stroke="#c49afa" fill="none" stroke-width="1.5" stroke-dasharray="8 4"/>`
 ]);
}
function initialize(d) {
 data=d;for(const [i,entry] of data.cases.entries())$('choice').append(new Option(entry.label,i));
 $('choice').onchange=e=>{row=Number(e.target.value);draw(data.cases[row]);};$('rot').onclick=()=>{az+=Math.PI/4;draw3d(data.cases[row]);};
 $('floors').textContent=`R7：床板中心 ${d.floors.R7floorCenterM} m、天端 ${d.floors.R7floorTopM} m（中心 +115 mm）。R8：床板厚 ${mm(d.floors.R8plankThicknessM)} mm、床上面 ${d.floors.R8floorTopM} m（既に天端）。R8の木箱を板中心に置く故障対照では ${mm(d.floors.test.centerFault.maxPenetrationAnyDownfaceM)} mm 貫入。板間の9 mmの隙間は意図的で、未支持領域を隠していません。R8の蔵内に桶は入っていません。`;
 $('cases').innerHTML='<tr><th>比較案</th><th>通常：浮き / 貫入 mm</th><th>支持面下：浮き / 貫入 mm</th><th>地表の局所勾配</th><th>模式線まで</th></tr>'+d.cases.map(o=>`<tr><td>${o.label}</td><td>${metric(o.detailed,'maxGapBaseM')} / ${metric(o.detailed,'maxPenetrationAnyDownfaceM')}</td><td>${o.support?metric(o.support,'maxGapBaseM')+' / '+metric(o.support,'maxPenetrationAnyDownfaceM'):'該当なし'}</td><td>${slope(o.localSlopeMPerM)}</td><td>${o.routeCenterDistanceModelM.toFixed(2)} m</td></tr>`).join('');
 $('limits').replaceChildren(...d.limitations.map(text=>{const li=document.createElement('li');li.textContent=text;return li;}));draw(d.cases[0]);
 window.groundResultReady=true;
}
fetch('data.json').then(r=>{if(!r.ok)throw Error(r.status);return r.json();}).then(initialize).catch(e=>{$('finding').textContent='計測JSONを読み込めません。確認版の起動用CMDを使ってください。';console.error(e)});
