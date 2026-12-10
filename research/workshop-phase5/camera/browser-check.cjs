const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const config=process.env;
const rows=[];
const controls=[];
const output=config.W5_TEST_OUTPUT||'w5-camera-results.json';
const json=(state,error)=>fs.writeFileSync(output,JSON.stringify({state,error,rows,controls,node:process.version},null,2)+'\n');
async function main(){
 const base=new URL(config.W5_TEST_URL||'http://127.0.0.1:8847/art/');
 assert.match(base.protocol,/^https?:$/,'Use the HTTP URL of the extracted art/ folder (W5_TEST_URL)');
 let pw;
 try{pw=require(config.W5_PLAYWRIGHT_MODULE||'playwright');}catch{throw Error('Playwright is missing: install the project-specified Playwright and its browsers or supply W5_PLAYWRIGHT_MODULE.');}
 const scale=[{name:'PC',width:1280,height:820},{name:'縦',width:390,height:844},{name:'横',width:844,height:390}];
 const names=['outdoor','indoor','water','storage','carry','rest','kamado','mat'];
 const selected=config.W5_TEST_ENGINES?.split(',')||['chromium','webkit'];
 if(!selected.length||selected.some(type=>!['chromium','webkit'].includes(type)))throw Error('W5_TEST_ENGINES must be chromium,webkit or either one');
 for(const type of selected){
  const executablePath=config['W5_'+type.toUpperCase()+'_EXECUTABLE']||undefined;
  const launch={executablePath,...(type==='chromium'&&config.W5_CHROMIUM_ARGS?{args:JSON.parse(config.W5_CHROMIUM_ARGS)}:{})};
  let browser;
  try{browser=await pw[type].launch(launch);}catch(error){throw Error(type+' launch failed. Install the matching browser runtime or set W5_'+type.toUpperCase()+'_EXECUTABLE. '+error.message);}
  try{
   const p=await browser.newPage({viewport:scale[0],acceptDownloads:true});
   p.setDefaultTimeout(Number(config.W5_TIMEOUT_MS||45000));
   const errors=[];
   p.on('pageerror',e=>errors.push(e.message));
   await p.goto(base.href);
   const wait=state=>p.waitForFunction(s=>document.querySelector('#status').dataset.state===s,state);
   await wait('ready');
   const actualNames=[...names,...await p.locator('#scene option[value^=phase5-]').evaluateAll(ops=>ops.map(o=>o.value))];
   if(config.W5_PHASE5_REQUIRED==='1')assert.deepEqual(actualNames.slice(names.length).sort(),['phase5-maint','phase5-prep','phase5-sort'],'Phase 5 scenes failed to load');
   // This oracle directly projects every authored vertex, not the fitter's cuboid, margins or solver.
   const project=opts=>p.evaluate(({negative,legacy})=>{
     const {T,camera:live,itemGroup}=window.__art4;
     const camera=live.clone();
     if(negative){camera.zoom=8;camera.updateProjectionMatrix();}
     if(legacy){
       camera.zoom=1;camera.near=.025;camera.far=80;
       camera.position.set(2.45*1.04,2.45*.86,2.45*1.18);
       camera.lookAt(0,.18,0);camera.updateProjectionMatrix();
     }
     camera.updateMatrixWorld(true);
     itemGroup.updateWorldMatrix(true,true);
     const v=new T.Vector3();let maxX=0,maxY=0,out=0,vert=0;const objects=[];
     itemGroup.children.forEach((root,index)=>{
       let count=0;
       root.traverseVisible(o=>{
         const a=o.isMesh&&o.geometry.attributes.position;if(!a)return;
         for(let i=0;i<a.count;i++){
           v.fromBufferAttribute(a,i).applyMatrix4(o.matrixWorld).project(camera);
           if(!Number.isFinite(v.x+v.y+v.z)||Math.max(Math.abs(v.x),Math.abs(v.y),Math.abs(v.z))>1.000001){out++;count++;}
           maxX=Math.max(maxX,Math.abs(v.x));maxY=Math.max(maxY,Math.abs(v.y));vert++;
         }
       });
       objects.push({index,out:count});
     });
     return {vert,out,maxX,maxY,objects,loaded:itemGroup.children.length,listed:document.querySelectorAll('#item-list li').length,overflow:document.documentElement.scrollWidth>innerWidth};
   },opts||{});
   const viewport=async s=>{await p.setViewportSize({width:s.width,height:s.height});await p.waitForFunction(()=>{const v=document.querySelector('#view');return Math.abs(window.__art4.camera.aspect-v.clientWidth/v.clientHeight)<1e-9;});};
   for(const s of scale){
    await viewport(s);
    for(const mode of actualNames){
     await p.locator('#scene').selectOption(mode);
     for(const quality of ['display','light']){
      await p.locator('#quality').selectOption(quality);await wait('ready');
      await p.locator('#near').click();await p.locator('#reset').click();
      const d=await project();
      assert.ok(d.vert>0&&d.loaded===d.listed&&d.out===0&&!d.overflow,d.vert+' vertices loaded; '+JSON.stringify(d));
      assert.ok(Math.max(d.maxX,d.maxY)<=.89,'Viewport margin breached');
      rows.push({type,version:browser.version(),view:s.name,width:s.width,height:s.height,mode,quality,...d});
      if(s.name==='縦'&&['outdoor','indoor','storage'].includes(mode))
       controls.push({type,mode,quality,legacy:await project({legacy:true})});
     }
    }
   }
   await viewport(scale[1]);await p.locator('#scene').selectOption('outdoor');await wait('ready');
   assert.ok((await project({negative:true})).out>0,'Oracle did not detect intentional clipping');
   await p.locator('#explode').click();assert.equal(await p.locator('#explode').getAttribute('aria-pressed'),'true');
   assert.equal((await project()).out,0,'Exploded fit clipped');
   await viewport(scale[2]);assert.equal((await project()).out,0,'Resize without reset clipped');
   await p.locator('#material').selectOption('study');
   await p.route('**/models/kamado-lite.glb',route=>route.abort());
   if(await p.locator('#quality').inputValue()!=='light'){await p.locator('#quality').selectOption('light');await wait('error');}
   await p.locator('#scene').selectOption('kamado');await wait('error');
   await p.unroute('**/models/kamado-lite.glb');await p.locator('#quality').selectOption('display');await wait('ready');
   assert.equal((await project()).out,0,'Recovery fit clipped');
   assert.deepEqual(errors,[]);
   if(config.W5_TEST_SCREENSHOTS){
    fs.mkdirSync(config.W5_TEST_SCREENSHOTS,{recursive:true});
    for(const s of scale.slice(0,2)){
     await viewport(s);await p.locator('#scene').selectOption('indoor');await wait('ready');await p.locator('#reset').click();
     await p.screenshot({path:path.join(config.W5_TEST_SCREENSHOTS,type+'-indoor-'+s.width+'.png')});
     await p.locator('#scene').selectOption('storage');await wait('ready');await p.locator('#reset').click();
     await p.screenshot({path:path.join(config.W5_TEST_SCREENSHOTS,type+'-storage-'+s.width+'.png')});
    }
   }
  }finally{await browser.close();}
 }
}
main().then(()=>{json('PASS');console.log(rows.length+' model/quality/viewport rows; oracle and recovery controls passed');}).catch(e=>{json('FAIL',e.stack);console.error(e);process.exitCode=1;});
