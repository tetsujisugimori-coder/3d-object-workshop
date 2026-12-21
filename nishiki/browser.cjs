const assert=require('node:assert/strict'),fs=require('node:fs');
const [base,engine,out]=process.argv.slice(2);
const pw=require(process.env.PLAYWRIGHT_MODULE||'playwright');
(async()=>{
 fs.mkdirSync(out,{recursive:true});
 const browser=await pw[engine].launch({...(process.env.BROWSER_EXECUTABLE?{executablePath:process.env.BROWSER_EXECUTABLE}:{}),args:engine==='chromium'?['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']:[]});
 const phase=(p,s)=>p.waitForFunction(s=>window.nishikiStudy?.phase===s,s,{timeout:22000});
 try{
 for(const width of [1280,390]){
  const p=await browser.newPage({viewport:{width,height:880}});const errors=[];p.on('pageerror',e=>errors.push(e.message));
  await p.goto(base);await p.getByRole('link',{name:'特別展示｜錦の御旗'}).click();await phase(p,'ready');
  assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),width);
  for(const model of ['pair','sun','moon']){
   await p.locator('[data-model="'+model+'"]').click();
   assert.equal(await p.evaluate(()=>nishikiStudy.id),model);
   assert(await p.evaluate(()=>nishikiStudy.renderCalls)>0);
   for(const view of ['front','rear','angle','side']){
    await p.locator('[data-view="'+view+'"]').click();
    const s=await p.evaluate(()=>nishikiStudy);
    assert.equal(s.view,view);
    if(view==='side')assert(Math.abs(s.camera[2]-s.target[2])<1e-7 && s.camera[0]>s.target[0]);
   }
  }
  await p.locator('[data-view="rear"]').click();
  await p.locator('#stage').screenshot({path:out+'/'+engine+'-'+width+'-rear.png'});
  await p.locator('[data-model="pair"]').click();await p.locator('[data-view="angle"]').click();
  await p.screenshot({path:out+'/'+engine+'-'+width+'-pair.png',fullPage:true});
  assert.deepEqual(errors,[]); console.log(engine,browser.version(),width,'PASS',await p.evaluate(()=>nishikiStudy));await p.close();
 }
 for(const fault of ['404','broken']){
  const p=await browser.newPage();
  await p.route('**/moon.glb',r=>r.fulfill({status:fault==='404'?404:200,body:'damaged'}));
  await p.goto(base+'nishiki/');await phase(p,'fallback');assert.equal(await p.locator('canvas').count(),0);
  await p.locator('[data-model="moon"]').click();
  await p.waitForFunction(()=>document.querySelector('#poster').naturalWidth>0);
  assert.match(await p.getByRole('status').textContent(),/実制作画像/);console.log(engine,fault,'PASS');await p.close();
 }
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
