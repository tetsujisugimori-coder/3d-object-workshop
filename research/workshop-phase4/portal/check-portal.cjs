const assert=require('node:assert/strict');
const fs=require('node:fs/promises');
const {join}=require('node:path');
const pw=require(process.env.PLAYWRIGHT_MODULE||'playwright');
const record=[];
(async()=>{
 const base=process.env.PREVIEW_URL||'http://127.0.0.1:8799/';
 const engine=process.argv[2]||'chromium';
 const out=process.argv[3]||'.';
 const browser=await pw[engine].launch({executablePath:process.env.BROWSER_EXECUTABLE,args:engine==='chromium'?['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']:[]});
 try{
 for(const width of [1280,390]){
 const page=await browser.newPage({viewport:{width,height:860},hasTouch:width===390,acceptDownloads:true});
 const unplanned=[]; page.on('request',r=>{if(/^https?:/.test(r.url())&&!r.url().startsWith(base))unplanned.push(r.url())});
 const faults=[]; page.on('pageerror',e=>faults.push(String(e)));
 await page.goto(base);
 await page.getByRole('heading',{name:/城の暮らし/}).waitFor();
 assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
 const paths=await page.locator('a').evaluateAll(xs=>xs.map(x=>x.href));
 assert.equal(paths.length,6);
 for(const url of paths){const r=await page.request.get(url);assert.equal(r.status(),200,url);}
 await page.screenshot({path:join(out,`portal-${engine}-${width}.png`),fullPage:true});
 await page.getByRole('link',{name:/端末試験票/}).click();
 await page.locator('[name=D01]').selectOption('PASS');
 await page.locator('[name=environment]').fill('fixture-browser-width-'+width);
 const downloading=page.waitForEvent('download');
 await page.getByRole('button',{name:/JSONで保存/}).click();
 const file=await downloading;
 assert.equal(file.suggestedFilename(),'Workshop4-device-result.json');
 const parsed=JSON.parse(await fs.readFile(await file.path(),'utf8'));
 assert.equal(parsed.D01,'PASS');assert.equal(parsed.D02,'NOT_RUN');assert.equal(parsed.environment,'fixture-browser-width-'+width);
 assert.deepEqual(unplanned,[]);assert.deepEqual(faults,[]);
 record.push({engine,version:browser.version(),width,links:6,download:'PASS',noExternal:true});
 await page.close();
 }
 }finally{await browser.close();}
 await fs.writeFile(join(out,`portal-${engine}.json`),JSON.stringify(record,null,2)+'\n');
 console.log(JSON.stringify(record));
})().catch(e=>{console.error(e);process.exitCode=1});
