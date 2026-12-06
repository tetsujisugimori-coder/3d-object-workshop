"""Check fixed GLB geometry/data contract without Blender or dependencies."""
import json, struct, sys, hashlib
from pathlib import Path
def parse(p):
 b=p.read_bytes(); magic,version,size=struct.unpack_from('<4sII',b)
 assert (magic,version,size)==(b'glTF',2,len(b))
 n,typ=struct.unpack_from('<I4s',b,12);assert typ==b'JSON'
 j=json.loads(b[20:20+n]);assert n+28+struct.unpack_from('<I',b,20+n)[0]==len(b)
 return b,j
root=Path(sys.argv[1])
for name,zmin,zmax in [('nobori',0,2.81),('sashimono',-.28,1.16)]:
 counts=[]
 for k in ['', '-lite']:
  p=root/(name+k+'.glb');b,j=parse(p)
  assert not j.get('images')
  assert len(j['nodes'])==(22 if k else 24)
  assert sum('_mark_' in n['name'] for n in j['nodes'])==(0 if k else 2)
  assert sum('_tie_' in n['name'] for n in j['nodes'])==8
  acc=j['accessors'];tri=sum(acc[p['indices']]['count']//3 for m in j['meshes'] for p in m['primitives']);counts.append(tri)
  morphs=[p.get('targets',[]) for m in j['meshes'] for p in m['primitives']]
  assert sum(bool(t) for t in morphs)==(0 if k else 11)
  for t in morphs: assert len(t) in (0,2)
  pole=next(n for n in j['nodes'] if n['name'].startswith(name+'_pole') and 'joint' not in n['name'])
  a=acc[j['meshes'][pole['mesh']]['primitives'][0]['attributes']['POSITION']]
  assert abs((max(a['max'])-min(a['min']))-(zmax-zmin))<.0001
  assert abs(pole['translation'][1]-(zmax+zmin)/2)<.0001
  print(p.name,len(b),tri,hashlib.sha256(b).hexdigest())
 assert counts[1]/counts[0]<.50
