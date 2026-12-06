import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {pathToFileURL} from 'node:url';

function hash(data) { return createHash('sha256').update(data).digest('hex'); }

export function auditHTML(bytes) {
  const html = bytes.toString('utf8');
  const problems = [];
  // Deliberately a markup subset; CSS / runtime fetch need browser tests.
  for (const [tag] of html.matchAll(/<(?:script|img|source|link|iframe|video|audio)\b[^>]*>/gi)) {
    for (const [, attr, dq, sq, uq] of tag.matchAll(/\s(src|href|poster|srcset)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))/gi)) {
      const url = dq ?? sq ?? uq;
      if (attr.toLowerCase() === 'srcset' || !/^(data:|#)/i.test(url)) problems.push('起動時外部参照候補: ' + attr + ' ' + url.slice(0,160));
    }
  }
  const payloads = new Map();
  for (const [uri, mime, raw] of html.matchAll(/data:(model\/gltf-binary|image\/jpeg|image\/png|image\/webp);base64,([A-Za-z0-9+/=]+)/g)) {
    if (payloads.has(uri)) continue;
    const data = Buffer.from(raw, 'base64');
    if (data.toString('base64') !== raw) problems.push('不正なBase64: ' + mime);
    if (mime === 'model/gltf-binary' && (data.length < 20 || data.toString('ascii',0,4) !== 'glTF' || data.readUInt32LE(4) !== 2 || data.readUInt32LE(8) !== data.length)) problems.push('GLB v2 ヘッダー不一致');
    payloads.set(uri, {mime,bytes:data.length,sha256:hash(data)});
  }
  const assets = [...payloads.values()];
  if (!assets.some(a => a.mime === 'model/gltf-binary')) problems.push('埋込GLBなし');
  if (!assets.some(a => a.mime.startsWith('image/'))) problems.push('埋込フォールバック画像なし');
  if (!/<img\b[^>]*\balt\s*=/i.test(html)) problems.push('画像代替テキスト候補なし');
  return {status:problems.length?'FAIL':'PASS',bytes:bytes.length,sha256:hash(bytes),assets,problems,scope:'static subset only'};
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const target = process.argv[2];
  if (!target) throw new Error('Usage: node scripts/audit-offline-viewer.mjs file.html');
  const out = auditHTML(readFileSync(target));
  console.log(JSON.stringify(out,null,2));
  if (out.status !== 'PASS') process.exitCode=1;
}
