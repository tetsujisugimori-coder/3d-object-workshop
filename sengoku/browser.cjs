const A=require('node:assert/strict');
const {resolve}=require('node:path');
const {pathToFileURL}=require('node:url');
const {mkdirSync}=require('node:fs');
const {chromium,webkit}=require(process.env.PLAYWRIGHT_MODULE);
const [mode,dest,url,ch,wpe]=process.argv.slice(2);
mkdirSync(dest,{recursive:true});
(async()=>{
 for(const [name,type,executablePath,args] of [['chromium',chromium,ch,['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']],[(wpe?'wpe':'webkit'),webkit,wpe,[]]]){
  const b=await type.launch({executablePath,args});try {
   for(const width of [1280,390]){
    const p=await b.newPage({viewport:{width,height:850}}),requests=[];
    p.on('request',r=>requests.push(r.url()));
    await p.goto(mode==='file'?pathToFileURL(resolve(url)).href:url);
    await p.waitForFunction(()=>window.sengoku,{}, {timeout:30000});
    const state=()=>p.evaluate(()=>window.sengoku);
    const init=await state();A.equal(init.state,'ready',JSON.stringify(init));A.equal(init.calls,46);A.deepEqual([...init.assets].sort(),['nobori:none','sashimono:none']);
    await p.getByRole('button',{name:'背負い式',exact:true}).click();
    await p.locator('#glyph').selectOption('toyotomi');
    await p.locator('#wind').selectOption('2');
    await p.getByRole('button',{name:'背面',exact:true}).click();
    const s=await state();A.equal(s.id,'sashimono');A.equal(s.view,'rear');A.equal(s.wind,2);A.equal(s.glyph,'toyotomi');A.equal(s.calls,24);A.deepEqual(s.assets,['sashimono:toyotomi']);A.ok(s.camera[2]<-6);
    await p.screenshot({path:resolve(dest,`${name}-${width}-rear.png`)});
    await p.getByRole('button',{name:'部品分解',exact:true}).click();
    A.equal((await state()).explode,true);
    A.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
    if(mode==='file')A.equal(requests.filter(x=>x.startsWith('http')).length,0);
    console.log(name,b.version(),width,mode,'PASS',JSON.stringify(s));
    await p.close();
   }
   if(mode==='http'){
    for(const fault of ['missing','corrupt']){
     const p=await b.newPage({viewport:{width:390,height:850}});
     await p.route('**/sashimono.glb',route=>route.fulfill({status:fault==='missing'?404:200,contentType:'model/gltf-binary',body:'NOT GLB'}));
     await p.goto(url);await p.waitForFunction(()=>window.sengoku?.state==='fallback');
     A.equal(await p.locator('#poster').isVisible(),true);
     console.log(name,fault,'fallback PASS');await p.close();
    }
   }
  }finally{await b.close();}
 }
})().catch(e=>{console.error(e);process.exitCode=1});
