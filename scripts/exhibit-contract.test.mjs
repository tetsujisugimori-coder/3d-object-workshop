import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile,mkdtemp,cp,writeFile,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {execFileSync} from 'node:child_process';
import {verifyGLB,verifyRelease,safePath} from './exhibit-contract.mjs';

test('fixed GLB header, length, chunk, external, and buffer fault controls',async()=>{
 const real=await readFile('assets/andon-a.glb');
 assert.equal(verifyGLB(real).meshNodes,48);
 for(const [offset,message] of [[0,/header/],[4,/header/],[8,/header/],[12,/chunk length/],[16,/JSON\+BIN/]]){
  const corrupt=Buffer.from(real);corrupt.writeUInt32LE(0xfffffffd,offset);
  assert.throws(()=>verifyGLB(corrupt),message);
 }
 const n=real.readUInt32LE(12),j=JSON.parse(real.subarray(20,20+n).toString());
 const fault=(mutate,pattern)=>{
  const x=structuredClone(j);mutate(x);
  const s=JSON.stringify(x), text=Buffer.from(s+' '.repeat((4-s.length%4)%4));
  const h=Buffer.from(real.subarray(0,20));h.writeUInt32LE(text.length,12);h.writeUInt32LE(real.length-n+text.length,8);
  assert.throws(()=>verifyGLB(Buffer.concat([h,text,real.subarray(20+n)])),pattern);
 };
 fault(x=>{x.buffers[0].uri='https://example.invalid/payload.bin';},/external resource/);
 fault(x=>{x.bufferViews[0].byteOffset=0x7fffffff;},/bufferView bounds/);
 fault(x=>{x.nodes[x.scenes[x.scene??0].nodes[0]].children=[x.scenes[x.scene??0].nodes[0]];},/cycle/);
});
test('allowlist rejects traversal and encoded paths',()=>{
 for(const x of ['../assets/a.glb','assets//a.glb','/a','assets/%2e%2e/x','a\\b','assets/.git/token','https://foo.test/a'])
  assert.equal(safePath(x),false,x);
 assert.equal(safePath('assets/andon-a.glb'),true);
});
test('published-byte baseline plus tamper and extra GLB faults',async()=>{
 const dir=await mkdtemp(path.join(tmpdir(),'workshop-build-test-'));
 try{
  execFileSync(process.execPath,['scripts/build.mjs',dir]);
  const baseline=await verifyRelease(process.cwd(),dir);assert.ok(baseline.files.length>8);
  const f=path.join(dir,'assets/andon-a.glb');const b=await readFile(f);b[b.length-9]^=1;await writeFile(f,b);
  await assert.rejects(verifyRelease(process.cwd(),dir),/Source\/release byte mismatch/);
  await cp('assets/andon-a.glb',f);await rm(f);
  await assert.rejects(verifyRelease(process.cwd(),dir),/Missing public asset/);
  await cp('assets/andon-a.glb',f);await cp('assets/andon-a.glb',path.join(dir,'unregistered.glb'));
  await assert.rejects(verifyRelease(process.cwd(),dir),/ENOENT/);
 }finally{await rm(dir,{force:true,recursive:true});}
});
