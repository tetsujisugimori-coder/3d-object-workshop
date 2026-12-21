import hashlib,json,struct
from pathlib import Path
import numpy as np
from math import isclose
P=Path('.')
manifest=json.loads((P/'manifest.json').read_text())
expected={'001':(.45,.25,.30),'002':(.28,.22,.28),'003':(.60,.38,.38),'004':(.32,.24,.32)}
def structure(b):
 magic,ver,length,js,type=struct.unpack_from('<4s4I',b)
 assert (magic,ver,length,type)==(b'glTF',2,len(b),0x4e4f534a)
 t=json.loads(b[20:20+js]); assert t['nodes'] and t['meshes'] and t['materials']
 return t
def bounds(data,j):
 js=struct.unpack_from('<I',data,12)[0];binary=20+js+8
 arr=[]
 def node(i, parent):
  n=j['nodes'][i]; mat=np.eye(4)
  if 'matrix' in n: mat=np.array(n['matrix']).reshape(4,4).T
  else:
   x,y,z,w=n.get('rotation',(0,0,0,1))
   mat[:3,:3]=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])@np.diag(n.get('scale',(1,1,1)))
   mat[:3,3]=n.get('translation',(0,0,0))
  mat=parent@mat
  if 'mesh'in n:
   for p in j['meshes'][n['mesh']]['primitives']:
    a=j['accessors'][p['attributes']['POSITION']]; assert a['componentType']==5126 and a['type']=='VEC3'
    v=j['bufferViews'][a['bufferView']]; assert v.get('byteStride',12)==12
    ps=np.frombuffer(data,dtype='<f4',count=a['count']*3,offset=binary+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,3)
    arr.extend(ps@mat[:3,:3].T+mat[:3,3])
  for c in n.get('children',[]):node(c,mat)
 for i in j['scenes'][j['scene']]['nodes']:node(i,np.eye(4))
 return np.array([np.min(arr,axis=0),np.max(arr,axis=0)])
r=[]
for name,p in manifest.items():
 b=(P/name).read_bytes()
 assert len(b)==p['bytes'] and hashlib.sha256(b).hexdigest()==p['sha256']
 t=structure(b); ident=name[5:8];bbox=bounds(b,t)
 dimensions=tuple(bbox[1]-bbox[0])
 assert all(isclose(a,e,abs_tol=.004) for a,e in zip(dimensions,expected[ident])),(name,dimensions)
 assert abs(bbox[0][1])<.001 and all(abs(bbox.mean(axis=0)[i])<.002 for i in (0,2)),(name,bbox)
 nodenames=[x.get('name','') for x in t['nodes'] if 'mesh'in x]
 # Check separable functional geometry through the serialized node names.
 parts={'001':['底板','長辺板','短辺板','蓋'],'002':['底板','縦側板','箍'],'003':['包み輪郭','結束縄','藁の筋'],'004':['底','縦芯','横編み','口縁']}[ident]
 assert all(any(k in n for n in nodenames) for k in parts),(name,nodenames[:12])
 if '-light' in name:assert p['triangles']<=5000 and len(b)<=1048576
 bad=bytes([b[0]^32])+b[1:]
 try: structure(bad)
 except AssertionError:pass
 else:raise AssertionError('header mutation passed')
 r.append({'name':name,'world_extents_m':list(dimensions),'base_y_m':float(bbox[0][1]),'parts_match':True,'rejects_glb_header_mutation':True})
(P/'checks.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r,indent=2))
