import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { verifyCatalogue, verifyAsset, sha256 } from './validate.mjs';
const read = p => readFileSync(new URL('../' + p, import.meta.url));
const cat = JSON.parse(read('data/catalog.json'));
const work = cat.works[0], geo = read(work.display.model), parts = JSON.parse(read(work.display.partIndex));
test('catalogue: unique entries, typed metadata, links', () => assert.equal(verifyCatalogue(cat), true));
test('model: fixed bytes, self-contained GLB and 85 matching parts', () => assert.deepEqual(verifyAsset(work, geo, parts), {nodes:85,materials:10}));
test('fallback JPEG exists', () => assert.equal(read(work.display.poster).readUInt16BE(0), 0xffd8));
test('duplicate identity is rejected', () => assert.throws(() => verifyCatalogue({...cat,studies:[...cat.studies,cat.studies[0]]}), /duplicate/));
test('non-local model file is rejected', () => {
  const c=structuredClone(cat); c.works[0].display.model='../private.zip'; assert.throws(() => verifyCatalogue(c), /asset path/);
});
test('missing research relation is rejected', () => {
  assert.throws(() => verifyCatalogue({...cat,studies: cat.studies.slice(0,2)}), /Broken study/);
});
test('truncated asset is rejected', () => assert.throws(() => verifyAsset(work,geo.subarray(0,512),parts), /identity/));
test('corrupt same-size asset is rejected', () => {
 const altered=Buffer.from(geo); altered[512]^=1;
 assert.throws(() => verifyAsset(work,altered,parts), /identity/);
});
test('invalid GLB header cannot pass with updated hash', () => {
 const bad=Buffer.from(geo); bad[0]=0;
 assert.throws(() => verifyAsset({...work,display:{...work.display,sha256:sha256(bad)}},bad,parts), /header/);
});
test('missing part is rejected', () => assert.throws(() => verifyAsset(work,geo,{parts:parts.parts.slice(1)}), /registry/));
test('research history cannot declare automatic model display', () => {
 const c=structuredClone(cat); c.studies[0].display={model:'assets/not-registered.glb'};
 assert.throws(() => verifyCatalogue(c), /auto-publish/);
});
