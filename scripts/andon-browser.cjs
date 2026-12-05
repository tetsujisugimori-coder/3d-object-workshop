const assert=require('node:assert/strict');
const {mkdir}=require('node:fs/promises');
const [base, engine='chromium',out='/tmp/andon2/screens']=process.argv.slice(2);
const pw=require(process.env.PLAYWRIGHT_MODULE||'playwright');
const args=engine==='chromium'?['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']:[];
(async()=>{
 await mkdir(out,{recursive:true});
 const browser=await pw[engine].launch({args,...(process.env.BROWSER_EXECUTABLE?{executablePath:process.env.BROWSER_EXECUTABLE}:{})});
 const awaitState=(page,s)=>page.waitForFunction(s=>window.andonStudy?.status===s,s,{timeout:30000});
 try {
 for(const width of [1280,390]){
  const page=await browser.newPage({viewport:{width,height:900}});const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.goto(base+'andon.html');await awaitState(page,'ready');
  const start=await page.evaluate(()=>andonStudy);
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
  assert.equal(start.views.length,2);assert.equal(await page.locator('canvas').count(),2);
  for(const view of start.views)assert(view.bounds.every((x,i)=>Math.abs(x-[240,250,365][i])<1));
  console.log(engine,browser.version(),width,JSON.stringify(start));
  await page.locator('.andon-grid').screenshot({path:`${out}/${engine}-${width}-off.png`});
  await page.locator('#light').click();assert(await page.evaluate(()=>andonStudy.lit));
  await page.locator('.andon-grid').screenshot({path:`${out}/${engine}-${width}-on.png`});
  await page.locator('#front').click();assert(Math.abs(await page.evaluate(()=>andonStudy.camera[0]))<.001);
  await page.locator('#interior').click();assert(await page.evaluate(()=>andonStudy.open));
  await page.locator('.andon-grid').screenshot({path:`${out}/${engine}-${width}-open.png`});
  await page.locator('#revision').selectOption('first');
  await page.waitForFunction(()=>andonStudy.status==='ready'&&andonStudy.revision==='first');
  assert.equal(await page.evaluate(()=>andonStudy.views[1].parts),37);
  await page.locator('#revision').selectOption('variants');
  await page.waitForFunction(()=>andonStudy.status==='ready'&&andonStudy.revision==='variants');
  assert.equal(await page.evaluate(()=>andonStudy.views[1].parts),41);assert.deepEqual(errors,[]);
  await page.goto(base);assert.equal(await page.getByRole('link',{name:/OBJ-002/}).count(),1);
  await page.locator('#research-link').click();
  const researchLink = page.getByRole('link', {name: /AI3D-004/});
  await researchLink.waitFor({state: 'visible'});
  assert.equal(await researchLink.getAttribute('href'), './andon.html');
  await page.close();
 }
 for(const fault of ['missing','corrupt','ids','dimension']){
  const page=await browser.newPage();
  if(fault==='missing')await page.route('**/andon-a.glb',r=>r.fulfill({status:404}));
  if(fault==='corrupt')await page.route('**/andon-b.glb',r=>r.fulfill({status:200,body:'broken'}));
  if(['ids','dimension'].includes(fault))await page.route('**/andon-study.json',async r=>{const resp=await r.fetch(),d=await resp.json();if(fault==='ids')d.variants[0].partNames.fill('duplicate');else d.variants[0].bounds=[1,2,3];await r.fulfill({response:resp,json:d});});
  await page.goto(base+'andon.html');await awaitState(page,'error');assert(await page.getByText('比較模型を表示できません。',{exact:false}).isVisible());console.log(engine,fault,await page.evaluate(()=>andonStudy.error));await page.close();
 }
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
