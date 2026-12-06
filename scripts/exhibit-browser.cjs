const assert=require('node:assert/strict');
const {mkdir,stat,readFile,writeFile}=require('node:fs/promises');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
const pw=require(process.env.PLAYWRIGHT_MODULE||'playwright');
const [base,engine,out]=process.argv.slice(2);
if(!base||!['chromium','webkit'].includes(engine)||!out)throw Error('Specify HTTP base, engine and output directory');
const home=new URL(base);assert.equal(home.hostname,'127.0.0.1');assert.ok(home.pathname.endsWith('/'));
const probes={
 watch:{page:'',global:'watchStudy',field:'status',fault:'error',asset:'watch.glb',failure:'#poster',toggle:['[data-camera=side]'],inspect:async p=>assert.equal(await p.evaluate(()=>watchStudy.nodes),85)},
 andon:{page:'andon.html',global:'andonStudy',field:'status',fault:'error',asset:'andon-a.glb',failure:'#comparison-status',label:/表示できません/,toggle:['#light','#front'],inspect:async p=>assert.equal(await p.evaluate(()=>andonStudy.views.length),2)},
 nishiki:{page:'nishiki/',global:'nishikiStudy',field:'phase',fault:'fallback',asset:'moon.glb',failure:'#poster',toggle:['[data-model=moon]','[data-view=rear]'],inspect:async p=>assert.deepEqual(await p.evaluate(()=>[nishikiStudy.id,nishikiStudy.view]),['moon','rear'])},
 sengoku:{page:'sengoku/',global:'sengoku',field:'state',fault:'fallback',asset:'sashimono.glb',failure:'#poster',toggle:['button[data-id=sashimono]','button[data-view=rear]'],inspect:async p=>assert.deepEqual(await p.evaluate(()=>[sengoku.id,sengoku.view]),['sashimono','rear'])}
};
const rows=[];

const terminal=(p,c)=>p.waitForFunction(([g,k,f])=>['ready',f].includes(window[g]?.[k]),[c.global,c.field,c.fault],{timeout:30000});
const status=(p,c)=>p.evaluate(([g,k])=>window[g]?.[k],[c.global,c.field]);
const checked=async (browser,c,id,caseName,url,width,inject,offline=false)=>{
 const p=await browser.newPage({viewport:{width,height:870},hasTouch:width===390,serviceWorkers:'block'}),errors=[],network=[];
 p.on('pageerror',e=>errors.push(e.message));
 try{
  await p.route(/^https?:\/\//,async route=>{
   const u=new URL(route.request().url());
   if(offline||u.origin!==home.origin){network.push(u.origin);return route.abort();}
   if(inject==='corrupt'&&u.pathname.endsWith('/'+c.asset))return route.fulfill({status:200,body:'not glb'});
   if(inject==='missing'&&u.pathname.endsWith('/'+c.asset))return route.fulfill({status:404});
   return route.continue();
  });
  if(inject==='no-webgl')await p.addInitScript(()=>{
   const get=HTMLCanvasElement.prototype.getContext;
   HTMLCanvasElement.prototype.getContext=function(k,...a){return /webgl/i.test(k)?null:get.call(this,k,...a);};
  });
  await p.goto(url);await terminal(p,c);
  assert.equal(await status(p,c),inject?c.fault:'ready');
  if(inject){
   await p.locator(c.failure).waitFor({state:'visible'});
   if(c.label)assert.match(await p.locator(c.failure).textContent(),c.label);
   if(!c.label)await p.waitForFunction(sel=>document.querySelector(sel)?.naturalWidth>0,c.failure);
  }else{
   assert.ok(await p.locator('canvas').count()>=1);
   for(const sel of c.toggle){
    const item=p.locator(sel);
    if(id==='sengoku'&&sel.startsWith('button[data-id='))await p.getByRole('button',{name:'背負い式',exact:true}).click();
    else if(id==='sengoku'&&sel==='button[data-view=rear]')await p.getByRole('button',{name:'背面',exact:true}).click();
    else await item.click();
   }
   await c.inspect(p);
   assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   if(!offline&&width===390)await p.screenshot({path:path.join(out,id+'-mobile.png'),timeout:30000});
  }
  assert.deepEqual(network,[],'External network attempted');assert.deepEqual(errors,[]);
  rows.push({id,case:caseName,width,status:'PASS'});
 }catch(e){rows.push({id,case:caseName,width,status:'FAIL',error:e.message});}
 finally {await p.close();}
};
(async()=>{
 await mkdir(out,{recursive:true});
 const current=JSON.parse(await readFile(process.env.WORKSHOP_MANIFEST||'workshop-evidence/release.json','utf8'));
 const opts=engine==='chromium'?{args:['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']}:{};
 if(process.env.BROWSER_EXECUTABLE)opts.executablePath=process.env.BROWSER_EXECUTABLE;
 const browser=await pw[engine].launch(opts);
 let version;
 try{
 version=browser.version();
 for(const e of current.exhibits){
   const c=probes[e.id];
   if(!c){rows.push({id:e.id,status:'FAIL',error:'Missing reviewed browser adapter'});continue;}
   const url=new URL(c.page,home).href;
   if(c.page){const entry=await browser.newPage();try{await entry.goto(home.href);const linked=await entry.evaluate(target=>[...document.querySelectorAll('a[href]')].some(a=>a.href===target),url);assert.equal(linked,true,'Missing catalogue entry for '+e.id);}catch(err){rows.push({id:e.id,case:'entry',status:'FAIL',error:err.message});}finally{await entry.close();}}
   for(const width of [1280,390])await checked(browser,c,e.id,'http',url,width);
   for(const inject of ['missing','corrupt','no-webgl'])await checked(browser,c,e.id,inject,url,390,inject);
   if(e.offline==='HTTP_ONLY')rows.push({id:e.id,case:'file',status:'NOT_APPLICABLE',reason:'Legacy HTTP viewer; no standalone deliverable in scope'});
   else{
    const f=path.resolve(process.env.WORKSHOP_OFFLINE||'workshop-offline',e.id+'.html');
    try{
     await stat(f);
     for(const width of [1280,390])await checked(browser,c,e.id,'file',pathToFileURL(f).href,width,undefined,true);
    }catch(err){rows.push({id:e.id,case:'file',status:'FAIL',error:err.message});}
   }
 }
 } finally{
  await browser.close();
  await writeFile(path.join(out,'results.json'),JSON.stringify({engine,version,rows},null,2)+'\n');
  for(const r of rows)console.log(JSON.stringify(r));
  if(rows.some(r=>r.status==='FAIL'))process.exitCode=1;
 }
})().catch(err=>{console.error(err);process.exitCode=1;});
