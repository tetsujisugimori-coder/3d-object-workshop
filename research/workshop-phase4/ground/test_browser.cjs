const {chromium,webkit}=require('playwright');
const {writeFileSync}=require('node:fs'),assert=require('node:assert/strict');
const folder=process.argv[2],base=process.argv[3],out=process.argv[4];
const cases=[];
(async()=>{
for(const [engine,path,kind] of [['Chromium',folder+'/chromium',chromium],['WPE-WebKit',folder+'/webkit-2336/minibrowser-wpe/MiniBrowser',webkit]]){
 const b=await kind.launch({executablePath:path,args:engine==='Chromium'?['--no-sandbox','--enable-unsafe-swiftshader','--use-angle=swiftshader']:[]});
 try{for(const w of [1280,390]){
  const p=await b.newPage({viewport:{width:w,height:900},hasTouch:w===390});
  const errs=[];p.on('pageerror',e=>errs.push(e.message));
  await p.goto(base+'/ground/');
  await p.waitForFunction(()=>window.workshopGroundState?.id==='honmaru'&&window.workshopGroundState.rendered===3);
  assert.equal(await p.evaluate(()=>innerWidth),await p.evaluate(()=>document.documentElement.scrollWidth));
  const options=await p.locator('#option option').count();assert.equal(options,8);
  for(let i=1;i<options;i++){
   await p.locator('#option').selectOption(String(i));
   assert.equal(await p.locator('#section polyline').count()>1,true);
  }
  await p.locator('#option').selectOption('0');
  assert.match(await p.locator('#metrics').textContent(),/30\.3 \/ 29\.5/);
  await p.locator('#area').selectOption('ninomaru');
  await p.waitForFunction(()=>window.workshopGroundState?.id==='ninomaru'&&window.workshopGroundState.rendered===4);
  await p.locator('#home').click(); await p.screenshot({path:out+'/'+engine+'-'+w+'.png'});
  await p.route('**/teoke.glb',route=>route.fulfill({status:404,body:'test-404'}));
  await p.locator('#area').selectOption('kitanomaru');
  await p.waitForFunction(()=>window.workshopGroundState?.id==='kitanomaru'&&window.workshopGroundState.rendered===2);
  assert.match(await p.locator('#status').textContent(),/欠落/);
  await p.unroute('**/teoke.glb');
  await p.locator('#area').selectOption('honmaru');
  await p.waitForFunction(()=>window.workshopGroundState?.id==='honmaru');
  await p.locator('#area').selectOption('kitanomaru');
  await p.waitForFunction(()=>window.workshopGroundState?.id==='kitanomaru'&&window.workshopGroundState.rendered===3);
  assert.deepEqual(errs,[]);
  cases.push({engine,version:b.version(),width:w,candidates:options,recovered:true,software:await p.evaluate(()=>{const g=document.createElement('canvas').getContext('webgl2'),x=g.getExtension('WEBGL_debug_renderer_info');return x?g.getParameter(x.UNMASKED_RENDERER_WEBGL):g.getParameter(g.RENDERER)})});
  await p.close();
 }} finally{await b.close()}
}
writeFileSync(out+'/browser.json',JSON.stringify(cases,null,2)+'\n');console.log(cases);
})().catch(e=>{console.error(e,cases);process.exitCode=1})
