"""blender -b -t 2 --python-exit-code 1 --python verify_blender.py"""
import bpy, json, hashlib, math
from pathlib import Path
P=Path(__file__).resolve().parent
results={}
for key,a in json.loads((P/'catalog.json').read_text()).items():
 result={}
 for field in ('native','normal','light','render'):
  meta=a[field];p=P/meta['path'];assert hashlib.sha256(p.read_bytes()).hexdigest()==meta['sha256'];assert p.stat().st_size==meta['byteSize']
  if field=='render':
   d=bpy.data.images.load(str(p),check_existing=False);assert tuple(d.size)==(560,420)
   result[field]={'imageSize':list(d.size),'bytes':p.stat().st_size};continue
  if field=='native':bpy.ops.wm.open_mainfile(filepath=str(p))
  else:
   bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p))
  dg=bpy.context.evaluated_depsgraph_get()
  objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
  v=[];tris=0
  for o in objects:
   m=o.evaluated_get(dg).data;m.calc_loop_triangles();tris+=len(m.loop_triangles);v.extend(o.matrix_world@x.co for x in m.vertices)
  assert tris>0 and v and all(all(map(math.isfinite,x)) for x in v)
  bounds=[[round(fn(x[i] for x in v),8) for i in range(3)] for fn in (min,max)]
  assert abs(bounds[0][2]) < 2e-6
  if field!='native':
   assert tris==meta['triangles'],(key,field,tris,meta['triangles'])
   assert all(abs(g-e)<2e-6 for gb,eb in zip(bounds,meta['meshBoundsBlender']) for g,e in zip(gb,eb)),(key,field,bounds,meta['meshBoundsBlender'])
  result[field]=dict(objectCount=len(objects),triangles=tris,computedBoundsBlenderM=bounds,bytes=p.stat().st_size)
 assert result['native']['triangles']==result['normal']['triangles']
 assert result['light']['triangles']<result['normal']['triangles']
 results[key]=result
(P/'verification.json').write_text(json.dumps({'producer':'Blender '+bpy.app.version_string+' / Work Cloud','scope':'self-review; 6 native loads, 12 GLB imports, 6 PNG loads; AABB and triangle count, not topology, visual quality, or industrial contact acceptance','models':results},indent=2)+'\n')
print('PASS 24/24 files loaded; bounds, geometry counts, byte counts, hashes')
