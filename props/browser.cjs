const {chromium,webkit}=require('../yama-work/repo/node_modules/playwright');
const {pathToFileURL}=require('node:url');
const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
const u=pathToFileURL(path.resolve('Yamanaka-Historical-Props.html')).href, rows=[];
const watch=(p,index,quality,status='ready')=>p.waitForFunction(({i,q,s})=>window.props?.status===s&&window.props.index===i&&window.props.quality===q,{i:index,q:quality,s:status},{timeout:20000});
(async()=>{for(const [name,b,loc] of [['chromium',chromium,'../yama-work/run-browser/chromium'],['webkit',webkit,'../yama-work/run-browser/webkit-2336/minibrowser-wpe/MiniBrowser']]){
 let browser;
 try{
 const opt={executablePath:path.resolve(loc),args:name==='chromium'?['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']:[]};browser=await b.launch(opt);
 for(const width of [1280,390]){
  const p=await browser.newPage({viewport:{width,height:830}});let http=0;
  await p.route(/^https?:/,r=>{http++;return r.abort()});
  try{
   await p.goto(u);await watch(p,0,'display');
   for(let i=0;i<4;i++){
    if(i)await p.locator('[data-index="'+i+'"]').click();
    await watch(p,i,'display');assert.ok(await p.evaluate(()=>window.props.meshes>0));
    await p.locator('#exploded').check();assert.ok(await p.evaluate(()=>window.props.exploded===true));
    await p.locator('[data-view=top]').click();assert.equal(await p.evaluate(()=>props.view),'top');
    await p.locator('#quality').selectOption('light');await watch(p,i,'light');
    await p.locator('#quality').selectOption('display');await watch(p,i,'display');
    await p.locator('#exploded').uncheck();assert.equal(await p.evaluate(()=>props.exploded),false);
   }
   assert.equal(http,0);assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   rows.push([name,browser.version(),width,'PASS', 'four models both LOD, explode, views, offline without HTTP']);
  }catch(e){rows.push([name,width,'FAIL',String(e)]);}finally{await p.close();}
 }
 for(const fault of ['disabled WebGL','same-size corrupt GLB']){
  const p=await browser.newPage();
  try {
   if(fault==='disabled WebGL')await p.addInitScript(()=>{const orig=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(type,...args){return /^webgl/.test(type)?null:orig.call(this,type,...args)}});
   else await p.addInitScript(()=>{Object.defineProperty(window,'propAssets',{set(v){const a=v.models[0].display, i=160;a[0]=a[0].slice(0,i)+(a[0][i]==='a'?'B':'a')+a[0].slice(i+1);Object.defineProperty(window,'propAssets',{value:v})}, configurable:true})});
   await p.goto(u);await watch(p,0,'display','fallback');assert.ok(await p.locator('#fallback').evaluate(x=>x.naturalWidth>0));
   rows.push([name,fault,'PASS']);
  }catch(e){rows.push([name,fault,'FAIL',String(e)]);}finally{await p.close();}
 }
 }catch(e){rows.push([name,'NOT_TESTED',String(e)]);}finally{await browser?.close();}
}})().finally(()=>{fs.writeFileSync('browser-results.json',JSON.stringify(rows,null,2)+'\n');console.log(JSON.stringify(rows));if(rows.length!==8||rows.some(t=>!t.includes('PASS')))process.exitCode=1});
