'use strict';
const {chromium,webkit}=require(process.env.PLAYWRIGHT_MODULE||'playwright');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const [url,engine,out]=process.argv.slice(2), type={chromium,webkit}[engine];
if(!url||!type||!out)throw Error('usage: node scripts/household-browser.cjs <site-base-url> <chromium|webkit> <evidence-dir>');
const dest=new URL('props/assembly/',url).href;
const rows=[], failures=[];
const wait=(p,status)=>p.waitForFunction(s=>workshopAssembly.status===s,status,{timeout:12000});
const data=p=>p.evaluate(()=>JSON.parse(JSON.stringify(workshopAssembly)));
fs.mkdirSync(out,{recursive:true});
(async()=>{
 const executablePath=process.env.BROWSER_PATH||undefined;
 const browser=await type.launch({executablePath,args:engine==='chromium'?['--use-angle=swiftshader','--enable-unsafe-swiftshader']:[]});
 const env={engine,version:browser.version(),head:process.env.TEST_HEAD||null,tree:process.env.TEST_TREE||null};
 async function check(name,width,fn){
  const p=await browser.newPage({viewport:{width,height:850}}); p.setDefaultTimeout(7000);
  try{ const observations=await fn(p);rows.push({name,width,result:'PASS',observations});}
  catch(e){const state=await data(p).catch(()=>null);rows.push({name,width,result:'FAIL',reason:String(e),state});failures.push(name);}
  finally{await p.close();}
 }
 try{
  for(const width of [1280,390])await check('real WebGL, all + individual, interaction and LOD',width,async p=>{
   await p.goto(dest); await wait(p,'ready');const a=await data(p);assert.equal(a.items.length,4);
   await p.waitForFunction(()=>workshopAssembly.draws>4&&workshopAssembly.visible.length===4&&workshopAssembly.visible.every(Boolean));
   const c=p.locator('canvas'), img=await c.screenshot();assert.ok(img.length>8000,'render must not be a flat canvas');
   await p.screenshot({path:path.join(out,'assembly-'+width+'.png')});
   assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   const first=(await data(p)).camera;await p.click('#orbit');await p.waitForFunction(f=>workshopAssembly.camera.some((v,i)=>Math.abs(v-f[i])>.01),first);
   const second=(await data(p)).camera;await p.click('#zoom');await p.waitForFunction(f=>workshopAssembly.camera.some((v,i)=>Math.abs(v-f[i])>.01),second);
   await p.click('#home');await p.waitForFunction(f=>workshopAssembly.camera.every((v,i)=>Math.abs(v-f[i])<.0001),first);
   for(const {id} of a.items){
    await p.selectOption('#model',id);await wait(p,'ready');const b=await data(p);assert.deepEqual(b.items.map(x=>x.id),[id]);
    await p.selectOption('#quality','light');await wait(p,'ready');const l=(await data(p)).items[0];assert.equal(l.lod,'light');assert.ok(l.bytes<b.items[0].bytes);
    await p.selectOption('#quality','display');await wait(p,'ready');
   }
   return {assets:a.items,canvasPngBytes:img.length};
  });
  for(const [name,code,edit] of [
   ['float','FLOATING:001',s=>s.replace('[-.38,0,-.25]','[-.38,.04,-.25]')],
   ['submerge','SUBMERGED:001',s=>s.replace('[-.38,0,-.25]','[-.38,-.04,-.25]')],
   ['overlap','ENVELOPE_OVERLAP',s=>s.replace('[.35,0,-.25]','[-.38,0,-.25]')],
   ['wrong dimensions','DIMENSION:001',s=>s.replace('[.450,.250,.300]','[.750,.250,.300]')],
   ['wrong origin','ORIGIN:001',s=>s.replace('const local=new T.Box3()','obj.position.x=.09;const local=new T.Box3()')],
   ['missing','MISSING_ASSET:001',null],['corrupt','ASSET_IDENTITY:001',null],['no WebGL','WEBGL',null],
  ])await check(name,390,async p=>{
   if(edit)await p.route('**/props/assembly/view.mjs',async r=>{const res=await r.fetch();const src=await res.text();const modified=edit(src);assert.notEqual(modified,src);await r.fulfill({response:res,body:modified});});
   if(name==='missing')await p.route('**/HOBJ-001-display.glb',r=>r.fulfill({status:404}));
   if(name==='corrupt')await p.route('**/HOBJ-001-display.glb',async r=>{const res=await r.fetch(), b=await res.body();b[55]^=1;await r.fulfill({response:res,body:b});});
   if(name==='no WebGL')await p.addInitScript(()=>{const get=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(kind,...args){return kind.startsWith('webgl')?null:get.call(this,kind,...args);};});
   await p.goto(dest);await wait(p,'error');assert.deepEqual((await data(p)).codes,[code]);return {detected:code};
  });
  const result={environment:env,rows};fs.writeFileSync(path.join(out,'results.json'),JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify({environment:env,pass:rows.length-failures.length,total:rows.length,failures}));if(failures.length)process.exitCode=1;
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
