import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {test} from 'node:test';
import {sha256} from './validate.mjs';
const read=p=>readFileSync(new URL('../'+p,import.meta.url));
const d=JSON.parse(read('assets/andon-study.json'));
const ref=JSON.parse(read('data/catalog.json')).linkedExhibits;
function verify(v,b){
 assert.match(v.model,/^\.\/assets\/andon-[ab](-first)?\.glb$/);
 assert.equal(b.length,v.bytes);assert.equal(sha256(b),v.sha256);
 assert.equal(b.readUInt32LE(0),0x46546c67);assert.equal(b.readUInt32LE(4),2);assert.equal(b.readUInt32LE(8),b.length);
 const len=b.readUInt32LE(12);
 assert.equal(b.readUInt32LE(16),0x4e4f534a);assert(len%4===0&&len<=b.length-20);
 const g=JSON.parse(b.subarray(20,20+len));assert(![...g.buffers,...g.images??[]].some(x=>x.uri));
 const names=g.nodes.filter(n=>n.mesh!==undefined).map(n=>n.name);
 assert.equal(names.length,v.parts);assert.equal(new Set(names).size,v.parts);assert.equal(new Set(v.partNames).size,v.parts);assert.deepEqual([...v.partNames].sort(),names.sort());
 assert(v.front.length&&v.front.every(id=>g.nodes.some(n=>n.name===id)));assert.deepEqual(v.bounds,[240,250,365]);return g;
}
test('separate work and research IDs with two versions', () => {
 assert.equal(d.workId, 'OBJ-002');
 assert.equal(d.id, 'AI3D-004');
 assert.equal(d.release, 'PUBLIC_EXHIBITION_APPROVED');
 assert.equal(d.first.length, 2);
 assert.equal(d.variants.length, 2);
 assert.deepEqual(ref.map(v => [v.id, v.studyId, v.version, v.registry, v.release]), [
  [d.workId, d.id, d.version, 'assets/andon-study.json', d.release]
 ]);
});
for(const v of [...d.variants,...d.first])test(v.model,()=>verify(v,read(v.model.slice(2))));
test('wrong SHA, invalid GLB identity and duplicate part rejected',()=>{
 const v=d.variants[0], b=read(v.model.slice(2)), changed=Buffer.from(b);
 changed[0]=0;assert.throws(()=>verify(v,changed));assert.throws(()=>verify({...v,sha256:sha256(changed)},changed));
 assert.throws(()=>verify({...v,partNames:Array(v.parts).fill(v.partNames[0])},b));
});
