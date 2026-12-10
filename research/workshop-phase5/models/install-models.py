"""Place validated Phase5 outputs into the private art viewer catalog."""
import argparse,json,hashlib
from pathlib import Path,PurePosixPath
p=argparse.ArgumentParser()
p.add_argument('asset_root',type=Path);p.add_argument('art_folder',type=Path)
a=p.parse_args()
entries=json.loads((a.asset_root/'catalog.json').read_text())
assert list(entries)==['sieve','paddle','broom','rope','trough','rack']
dest=a.art_folder/'catalog.json'
merged=json.loads(dest.read_text())
for key,entry in entries.items():
  if key in merged: raise SystemExit('would replace existing asset '+key)
  for variant in ('normal','light','native','render'):
    v=entry[variant]; f=PurePosixPath(v['path'])
    if f.is_absolute() or '..' in f.parts: raise SystemExit('unsafe member')
    b=(a.asset_root/f).read_bytes()
    if len(b)!=v['byteSize'] or hashlib.sha256(b).hexdigest()!=v['sha256']: raise SystemExit('asset mismatch '+str(f))
    if variant not in ('normal','light'):continue
    target=a.art_folder/'models'/(key+('-lite' if variant=='light' else '')+'.glb')
    with target.open('xb') as out:out.write(b)
  merged[key]=entry
dest.write_text(json.dumps(merged,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
