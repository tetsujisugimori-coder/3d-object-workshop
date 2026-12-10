const fs=require('node:fs');
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright-core');
(async()=>{const browser=await chromium.launch({executablePath:process.env.BROWSER_EXECUTABLE,args:process.env.BENCH_SWIFTSHADER==='1'?['--no-sandbox','--disable-dev-shm-usage','--use-angle=swiftshader','--enable-unsafe-swiftshader']:[]});
const rows=[],models=['../phase3/assets/HOBJ-001-display.glb','../crate/display.glb','../crate/light.glb','../crate/exact.glb','../phase3/assets/HOBJ-001-light.glb'];
try{for(let rep=0;rep<3;rep++)for(let step=0;step<models.length;step++){
 const ix=(rep+step)%models.length,file=models[ix];
 const page=await browser.newPage({viewport:{width:640,height:420},deviceScaleFactor:1});
 try{
   await page.goto((process.env.BENCH_ORIGIN||'http://127.0.0.1:8771')+'/gpu/crate-bench.html');
   await page.waitForFunction(()=>window.crateBench);
   rows.push({...await page.evaluate(file=>crateBench(file),file),rep,status:'PASS_MEASURED'});
   if(rep===0)await page.screenshot({path:'crate-'+ix+'.png'});
 }catch(e){rows.push({file,rep,status:'NOT_RUN_OR_ABORTED',reason:String(e)});}
 finally{await page.close();}
 fs.writeFileSync('crate-results.json',JSON.stringify({rows},null,2));
 console.log(rows.at(-1));
}}finally{await browser.close()}})().catch(e=>{console.error(e);process.exitCode=1})
