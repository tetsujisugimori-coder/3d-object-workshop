import copy, hashlib, json, math
from pathlib import Path
# Reuse the independent raw-buffer reader and dimension/manifest checks.
exec(Path('check.py').read_text().split('\nr=[]')[0])
def verify(b,j,k):
 assert all('pbrMetallicRoughness' in m and max(m['pbrMetallicRoughness'].get('baseColorFactor',[1,1,1])[:3])<.96 for m in j['materials'])
 g=bounds(b,j); e=expected[k]
 assert np.allclose(g[1]-g[0],e,atol=.004,rtol=0)
 assert abs(g[0][1])<.001
rows=[]
for k in expected:
 b=Path('HOBJ-'+k+'-display.glb').read_bytes()
 original=structure(b);verify(b,original,k)
 root=original['scenes'][original['scene']]['nodes'][0]
 for fault in ['axis tilt 90deg','floor penetration 30mm','white/missing material']:
  g=copy.deepcopy(original)
  if fault.startswith('axis'):g['nodes'][root]['rotation']=[math.sqrt(.5),0,0,math.sqrt(.5)]
  elif fault.startswith('floor'):g['nodes'][root]['translation']=[0,-.03,0]
  else:del g['materials'][0]['pbrMetallicRoughness']['baseColorFactor']
  try: verify(b,g,k)
  except AssertionError:rows.append([k,fault,'rejected'])
  else:raise AssertionError((k,fault,'false pass'))
Path('geometry-faults.json').write_text(json.dumps(rows,indent=2)+'\n')
print(f'{len(rows)}/12 negative controls rejected')
