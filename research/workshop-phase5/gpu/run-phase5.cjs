const fs=require('node:fs');const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright-core');
(async()=>{const browser=await chromium.launch({executablePath:process.env.BROWSER_EXECUTABLE,args:process.env.BENCH_SWIFTSHADER==='1'?['--no-sandbox','--disable-dev-shm-usage','--use-angle=swiftshader','--enable-unsafe-swiftshader']:[]});
const page=await browser.newPage({viewport:{width:1000,height:720},deviceScaleFactor:1});let rows=[];
try{await page.goto((process.env.BENCH_ORIGIN||'http://127.0.0.1:8769')+'/gpu/');await page.waitForFunction(()=>Boolean(window.bv)); console.log(await page.evaluate(()=>bv.gpuInfo()));
const run=async(kind,n,mode,rep,moving=false)=>{
 try {const a=await page.evaluate(x=>bv.bench(x),{kind,n,mode,moving});rows.push({...a,rep,status:'PASS_MEASURED'});console.log(kind,n,mode,rep,a.frameMedianMs,a.frames[0].calls)} catch(e){rows.push({kind,n,mode,rep,moving,status:'NOT_RUN_OR_ABORTED',reason:String(e)});console.log(String(e))}
 fs.writeFileSync(process.env.BENCH_RESULTS||'results-phase5.json',JSON.stringify({rows},null,2))
};
for(const kind of ['flag','crate','bucket','bale','basket'])for(const n of [10,100])for(let rep=0;rep<3;rep++)for(const mode of (rep%2?['instance','individual']:['individual','instance'])) await run(kind,n,mode,rep);
for(let rep=0;rep<3;rep++)for(const mode of (rep%2?['lod-stable','lod']:['lod','lod-stable'])) await run('crate',100,mode,rep,true);
await page.screenshot({path:'lod-browser.png'});}finally{await browser.close()}})().catch(e=>{console.error(e);process.exitCode=1})
