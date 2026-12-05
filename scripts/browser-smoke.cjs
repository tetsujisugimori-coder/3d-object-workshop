/* Usage: node scripts/browser-smoke.cjs <HTTP URL> <chromium|webkit> [output-dir].
 * Keep the server and runner on the same machine. The URL can have a Pages base path. */
const assert = require('node:assert/strict');
const {mkdir} = require('node:fs/promises');
const {join} = require('node:path');
const [url, engine = 'chromium', output = 'browser-evidence'] = process.argv.slice(2);
if (!url || !['chromium', 'webkit'].includes(engine)) {
  throw new Error('Specify HTTP URL and chromium or webkit');
}
const runtime = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const exe = process.env.BROWSER_EXECUTABLE;
const args = engine === 'chromium' ? ['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader'] : [];
const boot = (page) => page.waitForFunction(() => ['ready','error'].includes(window.watchStudy?.status), null, {timeout:90000});
const direction = (i, sign, page) => page.waitForFunction(([i, sign]) => window.watchStudy.camera[i] * sign > 2,[i, sign]);
const picture = (page, selector, name) => page.locator(selector).screenshot({path:join(output, name+'.png'), timeout:90000});
(async()=>{
  await mkdir(output,{recursive:true});
  const browser = await runtime[engine].launch({args, ...(exe?{executablePath:exe}:{})});
  console.log(engine, browser.version(), url);
  try {
    for(const width of [1280,390]) {
      const page = await browser.newPage({viewport:{width,height:900},hasTouch:width===390});
      const prefix=engine+'-'+width;
      const errors=[];
      page.on('pageerror',error=>errors.push(String(error)));
      await page.goto(url);
      await boot(page);
      assert.equal(await page.evaluate(()=>window.watchStudy.status),'ready',
        JSON.stringify(await page.evaluate(()=>window.watchStudy)));
      assert.equal(await page.evaluate(()=>window.watchStudy.nodes),85);
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
      await page.locator('#view canvas').scrollIntoViewIfNeeded();
      await picture(page,'#work-detail',prefix+'-watch');
      await page.locator('#glass').click();
      await page.waitForFunction(()=>!window.watchStudy.sample('Crystal').visible);
      await picture(page,'.viewport',prefix+'-dial');
      await page.locator('#glass').click();
      for(const [name,coordinate,sign] of [['front',1,1],['back',1,-1],['side',0,1],['top',2,-1]]){
        await page.locator('[data-camera='+name+']').click();
        await direction(coordinate,sign,page);
      }
      await page.locator('[data-camera=reset]').click();
      await page.waitForFunction(()=>window.watchStudy.camera[2]<-1);
      const dist = await page.evaluate(()=>Math.hypot(...window.watchStudy.camera));
      await page.locator('[data-zoom="1"]').click();
      await page.waitForFunction(dist=>Math.hypot(...window.watchStudy.camera)<dist,dist);
      await page.locator('#mode').selectOption('movement');
      await page.waitForFunction(()=>window.watchStudy.mode==='movement'&&!window.watchStudy.sample('CaseBand').visible);
      await picture(page,'.viewport',prefix+'-movement');
      await page.locator('#mode').selectOption('explode');
      await page.waitForFunction(()=>window.watchStudy.mode==='explode');
      await picture(page,'.viewport',prefix+'-exploded');
      await page.locator('#mode').selectOption('section');
      await page.waitForFunction(()=>window.watchStudy.mode==='section');
      await page.locator('#run').click();
      await page.waitForFunction(()=>window.watchStudy.elapsed>.1);
      await page.locator('#run').click();
      await page.locator('#mode').selectOption('single');
      await page.locator('#part').selectOption('CaseBand');
      await page.waitForFunction(()=>window.watchStudy.mode==='single'&&window.watchStudy.selected==='CaseBand');
      await page.locator('#power').click();
      assert.equal(await page.locator('#power').getAttribute('aria-pressed'),'true');
      await page.locator('#category').selectOption({label:'工芸品'});
      assert.equal(await page.locator('#work-list li').count(),1);
      assert.match(await page.locator('#work-list').innerText(),/印籠/);
      await page.locator('#research-link').click();
      assert.equal(await page.locator('#compare-left').inputValue(),'AI3D-003');
      await page.locator('#compare-right').selectOption('AI3D-002');
      assert.equal(await page.locator('#comparison article').count(),2);
      assert.match(await page.locator('#comparison').innerText(),/村正/);
      await picture(page,'#comparison',prefix+'-research');
      await page.locator('#study-list').getByRole('link',{name:/種子島銃/}).click();
      await page.waitForFunction(()=>document.querySelector('#study-detail').textContent.includes('AI3D-001'));
      assert.match(await page.locator('#study-detail').innerText(),/AI3D-001/);
      assert.deepEqual(errors,[]);
      await page.close();
      console.log(prefix,'85 parts, viewport, camera, zoom, modes, animation, parts, filter, comparison, research detail: PASS');
    }
    for(const type of ['missing-glb','broken-glb','missing-parts','broken-parts']){
      const page=await browser.newPage();
      const target=type.endsWith('glb')?'watch.glb':'parts-index.json';
      await page.route('**/'+target,route=>route.fulfill({status:type.startsWith('missing')?404:200,body:'not valid data'}));
      await page.goto(url);
      await boot(page);
      assert.equal(await page.evaluate(()=>window.watchStudy.status),'error');
      assert(await page.locator('#poster').isVisible());
      assert(await page.locator('#run').isDisabled());
      await page.close();
      console.log(type,'fallback: PASS');
    }
    const page=await browser.newPage();
    await page.route('**/data/catalog.json',route=>route.fulfill({status:200,body:'{broken'}));
    await page.goto(url);
    await page.waitForFunction(()=>document.querySelector('#catalog-status').textContent.includes('読み込めません'));
    assert(await page.locator('#work-detail').isHidden());
    await page.close();
    console.log('broken catalog fallback: PASS');
  } finally { await browser.close(); }
})().catch(error=>{ console.error(error); process.exitCode=1;});
