const {chromium,webkit}=require('/opt/codex/runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('fs'),assert=require('node:assert/strict');const base='http://127.0.0.1:8844/workshop4-art/';
(async()=>{
const rows=[];for(const [type,eng,conf] of [
['Chromium',chromium,{executablePath:'/workspace/scratch/e622c1e9421e/yama-work/run-browser/chromium',args:['--no-sandbox','--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader']}],['WPE WebKit',webkit,{executablePath:'/workspace/scratch/e622c1e9421e/yama-work/run-browser/webkit-2336/minibrowser-wpe/MiniBrowser'}]])
{
 if(process.env.W4_BROWSER && !type.includes(process.env.W4_BROWSER))continue; const browser=await eng.launch(conf);
 for(const w of [1280,390]){
  const viewport={width:w,height:w===390?844:820},p=await browser.newPage({viewport});const errors=[];p.on('pageerror',e=>errors.push(e.message));
  await p.goto(base);await p.waitForFunction(()=>document.querySelector('#status').dataset.state==='ready');
  for(const mode of ['outdoor','indoor','water','storage','carry','rest','kamado','mat']){
   await p.locator('#scene').selectOption(mode);
   for (const q of ['display','light']){
    await p.locator('#quality').selectOption(q);
    await p.waitForFunction(()=>document.querySelector('#status').dataset.state==='ready'&&!document.querySelector('#status').textContent.includes('読み込み中'));
    const d=await p.evaluate(()=>{const {r,scene,modes}=window.__art4;const s=document.querySelector('#scene').value;const gl=r.getContext();const ext=gl.getExtension('WEBGL_debug_renderer_info');return {calls:r.info.render.calls,triangles:r.info.render.triangles, count:document.querySelectorAll('#item-list li').length,expected:modes[s][2].length,metrics:document.querySelector('#status').textContent,renderer:ext?gl.getParameter(ext.UNMASKED_RENDERER_WEBGL):'UNAVAILABLE',overflow:document.documentElement.scrollWidth>innerWidth};});assert.equal(d.count,d.expected);assert.ok(d.calls>1&&d.triangles>50);assert.equal(d.overflow,false); let timing=null;if(type==='Chromium'&&w===1280){
     timing=await p.evaluate(async()=>{let t=performance.now();const f=[];for(let i=0;i<21;i++){await new Promise(requestAnimationFrame);const n=performance.now();if(i>4)f.push(n-t);t=n;}f.sort((a,b)=>a-b);return {frames:f.length,frameP50:f[8],frameP95:f[15]};});
    }rows.push({type,w,mode,q,...d,timing});
   }
  }
  await p.locator('#near').click();await p.locator('#explode').click();assert.equal(await p.locator('#explode').getAttribute('aria-pressed'),'true');
  await p.locator('#material').selectOption('study');
  const got=p.waitForEvent('download');await p.locator('#measure').click();await p.waitForFunction(()=>window.__art4.data!==null);await p.locator('#save').click();await got;
  await p.route('**/models/kamado-lite.glb',route=>route.abort());
  await p.locator('#scene').selectOption('kamado');await p.waitForFunction(()=>document.querySelector('#status').dataset.state==='error');
  await p.unroute('**/models/kamado-lite.glb');await p.locator('#quality').selectOption('display');await p.waitForFunction(()=>document.querySelector('#status').dataset.state==='ready'&&!document.querySelector('#status').textContent.includes('読み込み中'));
  assert.deepEqual(errors,[]);
  if(type==='Chromium'){
   await p.locator('#scene').selectOption(w===390?'indoor':'outdoor');await p.locator('#material').selectOption('base');await p.waitForFunction(()=>document.querySelector('#status').dataset.state==='ready'&&!document.querySelector('#status').textContent.includes('読み込み中'));
   await p.screenshot({path:`images/web-${w}.png`});
  }
  await p.close();
 }
 await browser.close();
 fs.writeFileSync(type.startsWith('WPE')?'browser-wpe-results.json':'browser-results.json',JSON.stringify(rows,null,2));
}
console.log(rows.length,'scene/mode rows; controls and missing-GLB recovery across four conditions');
})().catch(e=>{console.error(e);process.exit(1)})
