const {chromium,webkit}=require(process.env.PLAYWRIGHT_MODULE||'playwright-core');
const {writeFileSync, mkdirSync}=require('node:fs');
const assert=require('node:assert/strict');
const out=process.argv[2]||'browser-results',url=process.env.GROUND_URL||'http://127.0.0.1:8766/';
mkdirSync(out,{recursive:true});
const cases=[];
(async()=>{
 for(const [name,binary,kind] of [['Chromium',process.env.CHROMIUM_BIN,chromium],['WPE-WebKit',process.env.WEBKIT_BIN,webkit]]) {
  if(!binary){cases.push({name,status:'NOT_RUN',reason:'Browser binary not specified'});continue}
  const b=await kind.launch({executablePath:binary,args:name==='Chromium'?['--no-sandbox']:[]});
  try{for(const width of [1280,390]){
   const p=await b.newPage({viewport:{width,height:870},hasTouch:width===390});
   const errors=[];p.on('pageerror',e=>errors.push(e.message));
   await p.goto(url);
   await p.waitForFunction(()=>window.groundResultReady);
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),width);
   assert.equal(await p.locator('#choice option').count(),7);
   // Pinned expected values come from Phase4 or from independent arithmetic in the check (floor .19/2).
   assert.match(await p.locator('#finding').textContent(),/30\.32 mm、貫入 29\.53 mm/);
   assert.match(await p.locator('#floors').textContent(),/95\.00 mm 貫入/);
   for(let i=1;i<=6;i++){
    await p.locator('#choice').selectOption(String(i));
    assert.ok(await p.locator('#contacts polygon').count()>100);
    assert.ok(await p.locator('#profile path').count()>=3);
   }
   await p.locator('#choice').selectOption('3');
   const canvas=()=>p.locator('#scene').evaluate(c=>c.toDataURL());
   const before=await canvas(); await p.locator('#rot').click();assert.notEqual(await canvas(),before);
   await p.screenshot({path:`${out}/${name}-${width}.png`,fullPage:true});
   await p.route('**/data.json',r=>r.fulfill({status:404,body:'fault'}));
   await p.reload();await p.getByText('計測JSONを読み込めません。',{exact:false}).waitFor();
   await p.unroute('**/data.json');await p.reload();await p.waitForFunction(()=>window.groundResultReady);
   assert.deepEqual(errors,[]);
   cases.push({name,width,version:b.version(),status:'PASS',options:7,rotates:true,missingJSONRecovery:true});
   await p.close();
  }}finally{await b.close()}
 }
 writeFileSync(out+'/browser.json',JSON.stringify(cases,null,2)+'\n');
 console.log(cases);
})().catch(e=>{console.error(e,cases);process.exitCode=1})
