import json, struct, sys, hashlib, math, os
for path in sys.argv[1:]:
 b=open(path,'rb').read(); n,=struct.unpack_from('<I',b,12); j=json.loads(b[20:20+n]); binary=b[n+28:]
 assert len(b)==struct.unpack_from('<I',b,8)[0]
 meshes=j['meshes']; prim=[p for m in meshes for p in m['primitives']]
 acc=j['accessors'];bv=j['bufferViews']
 def values(index):
  a=acc[index];v=bv[a['bufferView']];n={'VEC2':2,'VEC3':3,'SCALAR':1}[a['type']]; f={5123:'H',5125:'I',5126:'f',5121:'B'}[a['componentType']]
  fmt='<'+str(n)+f; start=v.get('byteOffset',0)+a.get('byteOffset',0)
  return [struct.unpack_from(fmt,binary,start+i*v.get('byteStride',struct.calcsize(fmt))) for i in range(a['count'])]
 report=dict(asset=os.path.basename(path),bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),meshes=len(meshes),primitives=len(prim),triangles=sum(acc[p['indices']]['count']//3 if 'indices' in p else acc[p['attributes']['POSITION']]['count']//3 for p in prim), vertices=sum(acc[p['attributes']['POSITION']]['count'] for p in prim),texture_bytes=sum(bv[x['bufferView']]['byteLength'] for x in j.get('images',[]) if 'bufferView' in x),textures=len(j.get('images',[])),materials=len(j.get('materials',[])),uv_primitives=sum('TEXCOORD_0' in p['attributes'] for p in prim),external_uris=[x['uri'] for k in ['images','buffers'] for x in j.get(k,[]) if 'uri' in x])
 assert not report['external_uris']
 normals=[x for p in prim for x in values(p['attributes']['NORMAL'])]
 uv=[x for p in prim if 'TEXCOORD_0' in p['attributes'] for x in values(p['attributes']['TEXCOORD_0'])]
 report.update(normals_finite_and_unit=all(abs(math.sqrt(sum(x*x for x in a))-1)<1e-5 for a in normals),uv_finite=all(all(math.isfinite(x) for x in a) for a in uv))
 if 'exact' in path or 'ANT-crate-light' in path:
  report['local_distinct_positions']=sum(len(set(values(p['attributes']['POSITION']))) for p in prim)
  report['local_distinct_pos_norm']=sum(len(set(zip(values(p['attributes']['POSITION']),values(p['attributes']['NORMAL'])))) for p in prim)
  report['local_distinct_pos_norm_uv']=sum(len(set(zip(*(values(p['attributes'][k]) for k in ('POSITION','NORMAL','TEXCOORD_0'))))) for p in prim)
  report['accessors']=len(acc)
 print(json.dumps(report))
