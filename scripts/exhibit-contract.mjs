import {createHash} from 'node:crypto';
import {readFile,readdir,lstat} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import path from 'node:path';

const require=(good,message)=>{if(!good)throw Error(message);};
const SHA=/^[a-f0-9]{64}$/;
export const hash=bytes=>createHash('sha256').update(bytes).digest('hex');
export const safePath=name=>typeof name==='string'&&
 /^[-a-zA-Z0-9_.]+(?:\/[-a-zA-Z0-9_.]+)*$/.test(name)&&
 name.split('/').every(p=>!p.startsWith('.'));
const within=(root,name)=>{
 require(safePath(name),'Invalid path: '+name);
 return path.join(root,name);
};
const parse=async(root,name)=>JSON.parse(await readFile(within(root,name),'utf8'));
const exists=async file=>{try {await lstat(file);return true;} catch(e){if(e.code==='ENOENT')return false;throw e;}};
async function files(root,sub='') {
 const result=[];
 for(const e of await readdir(sub?within(root,sub):root,{withFileTypes:true})){
  const f=sub?sub+'/'+e.name:e.name;
  if(e.name==='.nojekyll'&&!sub)continue;
  require(safePath(f),'Unexpected published path '+f);
  if(e.isDirectory())result.push(...await files(root,f));
  else { require(e.isFile(),'Unsafe published file '+f);result.push(f); }
 }
 return result.sort();
}
const nameset=items=>new Set(items);
export function verifyGLB(bytes){
 const req=(ok,error)=>require(ok,'GLB '+error);
 req(bytes.length>=24&&bytes.readUInt32LE(0)===0x46546c67&&bytes.readUInt32LE(4)===2&&bytes.readUInt32LE(8)===bytes.length,'header');
 const chunks=[];
 for(let p=12;p<bytes.length;){
  req(p+8<=bytes.length,'chunk header');const size=bytes.readUInt32LE(p);
  req(size%4===0&&p+8+size<=bytes.length,'chunk length');
  chunks.push([bytes.readUInt32LE(p+4),bytes.subarray(p+8,p+8+size)]);p+=8+size;
 }
 req(chunks.length===2&&chunks[0][0]===0x4e4f534a&&chunks[1][0]===0x004e4942,'self-contained JSON+BIN required');
 const json=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(chunks[0][1])), bin=chunks[1][1];
 req(json.asset?.version==='2.0'&&Array.isArray(json.buffers)&&json.buffers.length===1,'asset metadata');
 req(![...json.buffers,...(json.images||[])].some(x=>x.uri!==undefined),'external resource');
 req(Number.isSafeInteger(json.buffers[0].byteLength)&&json.buffers[0].byteLength>0&&
   bin.length-json.buffers[0].byteLength>=0&&bin.length-json.buffers[0].byteLength<=3,'BIN coverage');
 const valid=(x,l)=>Number.isInteger(x)&&x>=0&&x<l;
 for(const v of json.bufferViews||[]){
  const start=v.byteOffset??0;
  req(v.buffer===0&&Number.isSafeInteger(start)&&start>=0&&Number.isSafeInteger(v.byteLength)&&v.byteLength>0&&
    start+v.byteLength<=json.buffers[0].byteLength,'bufferView bounds');
 }
 req(Array.isArray(json.nodes)&&Array.isArray(json.meshes)&&json.meshes.length>0&&json.scenes?.length,'scene');
 const seen=nameset([]);
 const walk=(ix,stack)=>{
  req(valid(ix,json.nodes.length)&&!stack.has(ix)&&!seen.has(ix),'scene graph cycle or duplicate');
  const n=json.nodes[ix];seen.add(ix);const next=new Set(stack).add(ix);
  for(const x of n.children||[])walk(x,next);
 };
 const chosen=json.scene??0;req(valid(chosen,json.scenes.length),'scene index');
 for(const ix of json.scenes[chosen].nodes||[])walk(ix,new Set());
 let meshNodes=0;
 for(const ix of seen){
  const n=json.nodes[ix];if(n.mesh===undefined)continue;
  req(valid(n.mesh,json.meshes.length),'mesh index');meshNodes++;
  for(const k of ['translation','rotation','scale','matrix'])if(n[k]!==undefined){
   req(Array.isArray(n[k])&&n[k].length===({translation:3,rotation:4,scale:3,matrix:16})[k]&&n[k].every(Number.isFinite),'node transform');
  }
  for(const p of json.meshes[n.mesh].primitives||[]){
   const a=json.accessors?.[p.attributes?.POSITION];
   req(a?.type==='VEC3'&&a.componentType===5126&&Number.isInteger(a.count)&&a.count>0&&
    valid(a.bufferView,json.bufferViews?.length),'POSITION declaration');
   const v=json.bufferViews[a.bufferView], o=a.byteOffset??0,s=v.byteStride??12;
   req(Number.isInteger(o)&&o>=0&&Number.isInteger(s)&&s>=12&&o+s*(a.count-1)+12<=v.byteLength,'POSITION bounds');
   req(a.min?.length===3&&a.max?.length===3&&[...a.min,...a.max].every(Number.isFinite)&&
     a.min.every((x,i)=>x<=a.max[i]),'POSITION range');
  }
 }
 req(meshNodes>0,'no visible-scene mesh nodes');return {json,meshNodes};
}

export async function discover(root){
 const c=await parse(root,'data/catalog.json'), a=await parse(root,'assets/andon-study.json');
 const entries=[
  {id:'watch',page:'index.html',axis:'Y-up',unit:'legacy model unit',origin:'registered part pivots',assets:c.works.map(x=>({path:x.display.model,sha256:x.display.sha256,bytes:x.display.bytes,parts:x.display.parts})),offline:'HTTP_ONLY'},
  {id:'andon',page:'andon.html',axis:'Y-up',unit:'m',origin:'model comparison datum',assets:[...a.variants,...a.first||[]].map(x=>({path:x.model.replace(/^\.\//,''),sha256:x.sha256,bytes:x.bytes,parts:x.parts})),offline:'HTTP_ONLY'}
 ];
 // Existing authored manifests are authoritative; legacy drafts may not be present on main.
 if(await exists(within(root,'nishiki'))){
  const n=await parse(root,'nishiki/media/SHA256.json');
  entries.push({id:'nishiki',page:'nishiki/index.html',axis:'Y-up',unit:'m',origin:'plinth at floor',offline:'GENERATED_FILE',assets:Object.entries(n).map(([f,d])=>({path:'nishiki/media/'+f,...d}))});
 }
 if(await exists(within(root,'sengoku'))){
  const rows=(await readFile(within(root,'sengoku/PUBLISHED.sha256'),'utf8')).trim().split(/\r?\n/).map(line=>{
   const m=/^([a-f0-9]{64})  ([-/a-zA-Z0-9_.]+)$/.exec(line);
   require(m&&m[2].startsWith('sengoku/media/'),'Invalid sengoku published hash entry');return {path:m[2],sha256:m[1]};
  });
  entries.push({id:'sengoku',page:'sengoku/index.html',axis:'Y-up',unit:'m',origin:'floor / attachment reference',offline:'GENERATED_FILE',assets:rows});
 }
 const directory=within(root,'workshop-exhibits');
 if(await exists(directory))for(const f of await readdir(directory)){
  require(/^[a-z][a-z0-9-]*\.json$/.test(f),'Invalid exhibit registry filename');
  const x=await parse(root,'workshop-exhibits/'+f);
  require(f===x.id+'.json'&&x.schema===1,'Manifest ID/schema mismatch');
  entries.push(x);
 }
 const ids=new Set(), assets=new Set();
 for(const e of entries){
  require(/^[a-z][a-z0-9-]*$/.test(e.id)&&!ids.has(e.id),'Duplicate or invalid ID');
  ids.add(e.id);
  require(safePath(e.page)&&e.page.endsWith('.html')&&['Y-up','Z-up'].includes(e.axis)&&
    typeof e.unit==='string'&&e.unit.length>0&&typeof e.origin==='string'&&e.origin.length>0&&
    ['HTTP_ONLY','GENERATED_FILE'].includes(e.offline)&&Array.isArray(e.assets)&&e.assets.length,'Invalid exhibit metadata '+e.id);
  for(const x of e.assets){
   require(safePath(x.path)&&!assets.has(x.path)&&SHA.test(x.sha256)&&
     (x.bytes===undefined||Number.isSafeInteger(x.bytes)&&x.bytes>0),'Asset manifest entry invalid '+x.path);
   assets.add(x.path);
  }
 }
 return {entries,assets};
}

export async function verifyRelease(root,dist){
 const {entries,assets}=await discover(root), published=await files(dist);
 const rows=[];
 for(const f of published){
  const a=await readFile(within(root,f)),b=await readFile(within(dist,f));
  require(a.equals(b),'Source/release byte mismatch '+f);
  if(f.endsWith('.glb'))require(assets.has(f),'Unregistered published GLB '+f);
  rows.push({path:f,bytes:b.length,sha256:hash(b)});
 }
 for(const e of entries){
  require(published.includes(e.page),'Missing public exhibit '+e.page);
  for(const x of e.assets){
   require(published.includes(x.path),'Missing public asset '+x.path);
   const b=await readFile(within(dist,x.path));require(hash(b)===x.sha256&&(x.bytes===undefined||b.length===x.bytes),'Manifest asset mismatch '+x.path);
   if(x.path.endsWith('.glb')){
    const glb=verifyGLB(b);require(x.parts===undefined||glb.meshNodes===x.parts,'Part count mismatch '+x.path);
   }
  }
 }
 return {schema:1,exhibits:entries.map(({id,axis,unit,origin,offline})=>({id,axis,unit,origin,offline})),files:rows};
}
if(process.argv[1]&&path.resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 const [root,dist]=process.argv.slice(2);require(root&&dist,'Usage: node scripts/exhibit-contract.mjs root dist');
 console.log(JSON.stringify(await verifyRelease(path.resolve(root),path.resolve(dist)),null,2));
}
