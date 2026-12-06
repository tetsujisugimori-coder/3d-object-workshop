import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { test } from 'node:test';
const path=name=>new URL('./media/'+name,import.meta.url);
const targets=['sun','moon'];
function glb(b){assert.equal(b.toString('ascii',0,4),'glTF');assert.equal(b.readUInt32LE(4),2);assert.equal(b.readUInt32LE(8),b.length);assert.equal(b.toString('ascii',16,20),'JSON');return JSON.parse(b.subarray(20,20+b.readUInt32LE(12)).toString());}
function inspect(j,id){
 const names=j.nodes.map(x=>x.name);
 assert.equal(names.length,15);assert.equal(new Set(names).size,15);assert.equal(j.scenes[0].nodes.length,15);
 for(const key of ['cloth','hem_top','hem_bottom','hem_fly','hem_hoist','insignia','pole','finial','plinth','socket',...Array.from({length:5},(_,i)=>'tie_'+(i+1))])assert(names.includes(id+'_'+key),key);
 function get(key){
   const n=j.nodes.find(n=>n.name===id+'_'+key),p=j.meshes[n.mesh].primitives[0];
   return { [Symbol.iterator]:undefined,node:n,material:j.materials[p.material],a:j.accessors[p.attributes.POSITION],p };
 }
 const c=get('cloth'),p=get('plinth'),f=get('finial'),m=get('insignia'),pole=get('pole');
 const rgba=c.material.pbrMetallicRoughness.baseColorFactor;assert(rgba[0]>.12&&rgba[0]>8*rgba[1]&&rgba[0]>5*rgba[2],'red material / no whiteout');
 const motif=m.material.pbrMetallicRoughness.baseColorFactor;
 if(id==='sun')assert(motif[0]>motif[1]&&motif[1]>motif[2]*3);
 else assert(motif[2]>motif[0]&&Math.abs(motif[0]-motif[2])<.16);
 const bounds=(obj,i)=>[obj.a.min[i]+(obj.node.translation?.[i]??0),obj.a.max[i]+(obj.node.translation?.[i]??0)];
 assert(Math.abs(bounds(c,0)[1]-bounds(c,0)[0]-.82)<.008);assert(Math.abs(bounds(p,1)[0])<.0002);
 assert(Math.abs(bounds(f,1)[1]-3.1085)<.001);
 assert(bounds(pole,1)[1]>=bounds(f,1)[0]-.002,'pole finial seam');
 assert(bounds(pole,1)[0]<=bounds(get('socket'),1)[1],'socket connection');
 assert(c.a.max[1]-c.a.min[1]>1.64 && c.a.max[2]-c.a.min[2]<.30,'Y-up heading');
 assert(c.material.doubleSided&&m.material.doubleSided,'two faces');
 for(const mesh of j.meshes)for(const pr of mesh.primitives)assert(Number.isInteger(pr.material),'missing material');
}
for(const id of targets)test(id+' fixed GLB',()=>inspect(glb(readFileSync(path(id+'.glb'))),id));
test('reject malformed binary',()=>assert.throws(()=>glb(Buffer.from('broken'))));
for(const [name,mutate] of [
 ['whiteout',j=>j.materials.find(m=>m.name.includes('Vermilion')).pbrMetallicRoughness.baseColorFactor=[1,1,1,1]],
 ['axis swap',j=>{const a=j.accessors[j.meshes[j.nodes[0].mesh].primitives[0].attributes.POSITION];[a.max[1],a.max[2]]=[a.max[2],a.max[1]];}],
 ['part omission',j=>j.nodes.pop()],
 ['floating base',j=>j.nodes.find(n=>n.name==='sun_plinth').translation=[0,.125,0]],
 ['one face only',j=>j.materials.find(m=>m.name.includes('Vermilion')).doubleSided=false],
 ])test('reject '+name,()=>{const j=glb(readFileSync(path('sun.glb')));mutate(j);assert.throws(()=>inspect(j,'sun'));});
test('media hashes',()=>{const expected=JSON.parse(readFileSync(path('SHA256.json')));for(const name of ['sun.glb','moon.glb','sun.jpg','moon.jpg','pair.jpg']){
 const b=readFileSync(path(name));assert.equal(b.length,expected[name].bytes);assert.equal(createHash('sha256').update(b).digest('hex'),expected[name].sha256);
}});
