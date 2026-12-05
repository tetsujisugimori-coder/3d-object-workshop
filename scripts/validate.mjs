import { createHash } from 'node:crypto';
const expect = (ok, error) => { if (!ok) throw Error(error); };
export const sha256 = x => createHash('sha256').update(x).digest('hex');
const releaseStates = new Set(['DRAFT_ONLY', 'PUBLIC_EXHIBITION_APPROVED']);
export function siblingAsset(name) {
  return typeof name === 'string' && /^assets\/[a-z0-9][a-z0-9._-]*$/i.test(name);
}
export function verifyCatalogue(cat) {
  expect(cat.schemaVersion === 1, 'Unknown schema version');
  const seen = new Set();
  for (const list of [cat.works, cat.studies, cat.candidates]) {
    expect(Array.isArray(list), 'Catalogue array required');
    for (const entry of list) {
      expect(typeof entry.id === 'string' && /^[A-Z0-9]+-\d{3}$/.test(entry.id) && !seen.has(entry.id), 'Invalid or duplicate ID');
      seen.add(entry.id);
      for (const f of ['title', 'category', 'summary']) expect(typeof entry[f] === 'string' && entry[f].trim(), 'Missing field: ' + f);
    }
  }
  for (const study of cat.studies) {
    expect(study.display === undefined && study.model === undefined, 'Research entries must not auto-publish models');
  }
  for (const item of cat.works) {
    expect(item.version && item.creator && releaseStates.has(item.rights?.release), 'Missing provenance or release status');
    for (const f of ['model','partIndex','poster']) expect(siblingAsset(item.display[f]), 'Invalid asset path');
    expect(/^[a-f0-9]{64}$/.test(item.display.sha256) && Number.isSafeInteger(item.display.bytes), 'Invalid asset identity');
    expect(item.studyIds.every(id => cat.studies.some(x => x.id === id)), 'Broken study reference');
    expect(item.sources.every(s => new URL(s.url).protocol === 'https:'), 'Non-HTTPS source');
  }
  return true;
}
export function verifyAsset(data, bytes, index) {
  const d = data.display;
  expect(bytes.length === d.bytes && sha256(bytes) === d.sha256, 'GLB identity mismatch');
  expect(bytes.length >= 24 && bytes.readUInt32LE(0) === 0x46546c67 && bytes.readUInt32LE(4) === 2 && bytes.readUInt32LE(8) === bytes.length, 'Bad GLB header');
  const n = bytes.readUInt32LE(12);
  expect(n <= bytes.length - 20 && n % 4 === 0 && bytes.readUInt32LE(16) === 0x4e4f534a, 'Bad GLB JSON chunk');
  const g = JSON.parse(bytes.subarray(20, 20+n).toString());
  expect(g.asset.version === '2.0' && ![...(g.images ?? []), ...(g.buffers ?? [])].some(x => x.uri), 'External GLB reference');
  const meshNodes = g.nodes.filter(x => x.mesh !== undefined);
  const names = new Set(meshNodes.map(x => x.name));
  expect(meshNodes.length === d.parts && names.size === d.parts && g.meshes.length === d.parts, 'Unexpected mesh count');
  expect(index.parts.length === d.parts && new Set(index.parts.map(x => x.id)).size === d.parts &&
    index.parts.every(p => names.has(p.id) && p.pivot.length === 3 && p.pivot.every(Number.isFinite)), 'Part registry mismatch');
  return { nodes: meshNodes.length, materials: g.materials.length };
}
