const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict'),{pathToFileURL}=require('node:url'),{chromium,webkit}=require(process.env.PLAYWRIGHT_MODULE);
const [file,dest,ch,wpe]=process.argv.slice(2);
fs.mkdirSync(dest,{recursive:true});
const records=[];
(async()=>{
 for(const [name,type,exe,args] of [['chromium',chromium,ch,['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']],['wpe',webkit,wpe,[]]]){
  const b=await type.launch({executablePath:exe,args});try{
   for(const width of [1280,390]){
    const p=await b.newPage({viewport:{width,height:830}}), errors=[], requests=[];
    p.on('pageerror',e=>errors.push(String(e)));p.on('request',r=>requests.push(r.url()));
    await p.goto(pathToFileURL(path.resolve(file)).href);
    await p.waitForFunction(()=>window.flagStage?.state==='ready',null,{timeout:20000});
    assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),true);
    const draw=async(mark)=>p.locator('#stage').screenshot({path:path.resolve(dest,name+'-'+width+'-'+mark+'.png')});
    const sample=()=>p.evaluate(()=>window.flagStage.clothSample());
    const stages=[];
    for(const mode of ['flat','drape','fold','wind']){
     await p.locator('#mode').selectOption(mode); stages.push(await sample());
     if(name==='chromium'&&width===1280&&mode!=='wind')await draw(mode);
    }
    assert.notDeepEqual(stages[0],stages[1]);assert.notDeepEqual(stages[1],stages[2]);
    await p.locator('#reset').click(); const stopped=await sample();
    await p.waitForTimeout(150);assert.deepEqual(await sample(),stopped);
    await p.locator('#toggle').click();await p.waitForTimeout(300);assert.notDeepEqual(await sample(),stopped);
    await p.locator('#side').selectOption('rear');await draw('wind-rear');await p.locator('#side').selectOption('front');
    await p.locator('#rows').click();
    const tests=name==='chromium'?[...[1,10,50,100,500].flatMap(n=>[[n,'shared'],[n,'instance']]),[50,'unique']]:[[1,'shared'],[50,'instance']];
    for(const [n,how] of tests){
     const r=await p.evaluate(a=>window.flagStage.bench(...a),[n,how]);
     assert.equal(r.triangles,n*2180);assert.equal(r.calls,how==='instance'?22:22*n);
     records.push({browser:name,version:b.version(),loadMs:await p.evaluate(()=>flagStage.loadMs),...r});
     console.log(name,width,n,how,r.calls,r.triangles,r.rafMeanMs,r.setupMs);
     if(name==='chromium'&&width===1280&&n===50&&how==='instance')await draw('instance-50');
    }
    assert.equal(requests.filter(x=>x.startsWith('http')).length,0);
    assert.deepEqual(errors,[]);
    await p.close();
   }
  }finally{await b.close();}
 }
})().catch(e=>{console.error(e);process.exitCode=1;}).finally(()=>fs.writeFileSync(path.join(dest,'benchmark.json'),JSON.stringify(records,null,2)+'\n'));
